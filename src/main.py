"""
Dental AI Receptionist - Main FastAPI Application
Redwood Family Dental & Orthodontics
"""

from fastapi import FastAPI, HTTPException, Request, BackgroundTasks, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
import json
from typing import Optional, Dict, Any
from datetime import datetime
import httpx
from loguru import logger

from .models import db, CallLog, DMLog, AppointmentRequest
from .conversation import ConversationManager
from .integrations import RingCentralHandler, MetaHandler, NexHealthHandler
from .escalation import EscalationManager

# Configure logging
logger.add(
    os.getenv("LOG_DIR", "./logs") + "/app_{time}.log",
    rotation="500 MB",
    retention="30 days",
    level=os.getenv("LOG_LEVEL", "INFO")
)

# Initialize FastAPI app
app = FastAPI(
    title="Dental AI Receptionist",
    description="AI-powered receptionist for Redwood Family Dental & Orthodontics",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize handlers
conversation_mgr = ConversationManager()
ringcentral_handler = RingCentralHandler()
meta_handler = MetaHandler()
nexhealth_handler = NexHealthHandler()
escalation_mgr = EscalationManager()

@app.on_event("startup")
async def startup_event():
    """Initialize database and services on startup"""
    logger.info("Starting Dental AI Receptionist service")
    await db.connect()
    logger.info("Database connected")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down Dental AI Receptionist service")
    await db.disconnect()

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Dental AI Receptionist",
        "practice": "Redwood Family Dental & Orthodontics",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/health")
async def health_check():
    """Detailed health check"""
    health_status = {
        "database": await db.is_connected(),
        "ringcentral": await ringcentral_handler.check_connection(),
        "meta": await meta_handler.check_connection(),
        "nexhealth": await nexhealth_handler.check_connection(),
    }

    all_healthy = all(health_status.values())

    return {
        "status": "healthy" if all_healthy else "degraded",
        "services": health_status,
        "timestamp": datetime.now().isoformat()
    }

# Webhook Models
class VoiceWebhook(BaseModel):
    call_id: str
    from_number: str
    to_number: str
    direction: str
    status: str
    transcript: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = {}

class DMWebhook(BaseModel):
    platform: str  # instagram, facebook, whatsapp
    sender_id: str
    recipient_id: str
    message_text: str
    timestamp: str
    metadata: Optional[Dict[str, Any]] = {}

class SchedulerWebhook(BaseModel):
    appointment_id: str
    patient_id: str
    provider_id: str
    location: str
    datetime: str
    type: str
    status: str
    metadata: Optional[Dict[str, Any]] = {}

@app.post("/webhooks/voice")
async def handle_voice_webhook(
    webhook: VoiceWebhook,
    background_tasks: BackgroundTasks
):
    """Handle incoming voice call webhook from RingCentral"""
    try:
        logger.info(f"Received voice webhook: {webhook.call_id}")

        # Log the call
        await CallLog.create(
            call_id=webhook.call_id,
            from_number=webhook.from_number,
            to_number=webhook.to_number,
            direction=webhook.direction,
            status=webhook.status,
            transcript=webhook.transcript
        )

        # Process based on call status
        if webhook.status == "ringing":
            # Answer the call
            response = await ringcentral_handler.answer_call(webhook.call_id)
            return {"status": "answered", "call_id": webhook.call_id}

        elif webhook.status == "connected" and webhook.transcript:
            # Process the conversation
            intent = await conversation_mgr.process_voice(webhook.transcript)

            # Check if escalation needed
            if await escalation_mgr.should_escalate(intent):
                logger.info(f"Escalating call {webhook.call_id}")
                await ringcentral_handler.transfer_to_staff(webhook.call_id)
                return {"status": "escalated", "call_id": webhook.call_id}

            # Handle based on intent
            response = await conversation_mgr.generate_response(intent, webhook.transcript)

            # Handle appointment requests
            if intent.get("type") == "appointment":
                background_tasks.add_task(
                    handle_appointment_request,
                    intent,
                    webhook.from_number
                )

            # Send response via TTS
            await ringcentral_handler.send_tts(webhook.call_id, response)

            return {
                "status": "processed",
                "call_id": webhook.call_id,
                "intent": intent.get("type")
            }

        elif webhook.status == "completed":
            # Update call log
            await CallLog.update(webhook.call_id, status="completed")
            return {"status": "completed", "call_id": webhook.call_id}

    except Exception as e:
        logger.error(f"Error handling voice webhook: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/webhooks/dm")
async def handle_dm_webhook(
    webhook: DMWebhook,
    background_tasks: BackgroundTasks
):
    """Handle incoming DM from social media platforms"""
    try:
        logger.info(f"Received DM from {webhook.platform}: {webhook.sender_id}")

        # Log the DM
        await DMLog.create(
            platform=webhook.platform,
            sender_id=webhook.sender_id,
            message=webhook.message_text,
            timestamp=webhook.timestamp
        )

        # Process the message
        intent = await conversation_mgr.process_text(webhook.message_text)

        # Check if escalation needed
        if await escalation_mgr.should_escalate(intent):
            logger.info(f"Escalating DM from {webhook.sender_id}")
            await meta_handler.escalate_to_human(
                webhook.platform,
                webhook.sender_id,
                webhook.message_text
            )
            return {"status": "escalated", "sender_id": webhook.sender_id}

        # Generate response
        response = await conversation_mgr.generate_response(intent, webhook.message_text)

        # Handle appointment requests
        if intent.get("type") == "appointment":
            # Send scheduling link
            scheduling_link = await nexhealth_handler.get_scheduling_link(
                location=intent.get("location", "San Mateo"),
                appointment_type=intent.get("appointment_type")
            )
            response += f"\\n\\nYou can schedule online here: {scheduling_link}"

            background_tasks.add_task(
                handle_appointment_request,
                intent,
                webhook.sender_id
            )

        # Send response
        await meta_handler.send_message(
            webhook.platform,
            webhook.sender_id,
            response
        )

        return {
            "status": "processed",
            "sender_id": webhook.sender_id,
            "intent": intent.get("type")
        }

    except Exception as e:
        logger.error(f"Error handling DM webhook: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/webhooks/dm")
async def verify_dm_webhook(request: Request):
    """Verify webhook for Meta platforms"""
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    if mode == "subscribe" and token == os.getenv("META_WEBHOOK_VERIFY_TOKEN"):
        logger.info("Meta webhook verified")
        return Response(content=challenge)
    else:
        logger.warning("Failed webhook verification")
        raise HTTPException(status_code=403, detail="Verification failed")

@app.post("/webhooks/scheduler")
async def handle_scheduler_webhook(webhook: SchedulerWebhook):
    """Handle appointment updates from NexHealth"""
    try:
        logger.info(f"Received scheduler webhook: {webhook.appointment_id}")

        # Update appointment status
        await AppointmentRequest.update(
            appointment_id=webhook.appointment_id,
            status=webhook.status
        )

        # Send confirmation message if booked
        if webhook.status == "confirmed":
            # Get patient contact info
            patient_info = await nexhealth_handler.get_patient(webhook.patient_id)

            if patient_info.get("phone"):
                message = f"Your appointment at Redwood Family Dental is confirmed for {webhook.datetime} at our {webhook.location} location. Reply STOP to opt out."
                # Send SMS confirmation via preferred channel
                logger.info(f"Sending confirmation to {patient_info['phone']}")

        return {
            "status": "processed",
            "appointment_id": webhook.appointment_id
        }

    except Exception as e:
        logger.error(f"Error handling scheduler webhook: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

async def handle_appointment_request(intent: Dict, contact_id: str):
    """Background task to handle appointment requests"""
    try:
        logger.info(f"Processing appointment request for {contact_id}")

        # Extract appointment details
        appointment_type = intent.get("appointment_type", "exam")
        location = intent.get("location", "San Mateo")
        preferred_time = intent.get("preferred_time")

        # Create appointment request record
        request = await AppointmentRequest.create(
            contact_id=contact_id,
            appointment_type=appointment_type,
            location=location,
            preferred_time=preferred_time,
            status="pending"
        )

        # Try to book via NexHealth
        if intent.get("patient_id"):
            result = await nexhealth_handler.book_appointment(
                patient_id=intent["patient_id"],
                appointment_type=appointment_type,
                location=location,
                preferred_time=preferred_time
            )

            if result.get("success"):
                await AppointmentRequest.update(
                    request.id,
                    status="booked",
                    appointment_id=result["appointment_id"]
                )
                logger.info(f"Appointment booked: {result['appointment_id']}")
            else:
                # Create callback task for staff
                logger.info(f"Creating callback task for {contact_id}")
                await create_callback_task(contact_id, intent)
        else:
            # New patient - create callback task
            await create_callback_task(contact_id, intent)

    except Exception as e:
        logger.error(f"Error handling appointment request: {str(e)}")

async def create_callback_task(contact_id: str, intent: Dict):
    """Create a callback task for staff to handle"""
    # This would integrate with practice management system
    # For now, log it
    logger.info(f"Callback task created for {contact_id}: {intent}")

# Admin endpoints
@app.get("/admin/stats")
async def get_stats():
    """Get service statistics"""
    stats = {
        "total_calls": await CallLog.count(),
        "total_dms": await DMLog.count(),
        "appointments_requested": await AppointmentRequest.count(),
        "appointments_booked": await AppointmentRequest.count(status="booked"),
        "escalations": await escalation_mgr.get_escalation_count()
    }
    return stats

@app.post("/admin/test-llm")
async def test_llm(message: str):
    """Test LLM response generation"""
    intent = await conversation_mgr.process_text(message)
    response = await conversation_mgr.generate_response(intent, message)

    return {
        "input": message,
        "intent": intent,
        "response": response,
        "should_escalate": await escalation_mgr.should_escalate(intent)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=os.getenv("APP_HOST", "0.0.0.0"),
        port=int(os.getenv("APP_PORT", 8080))
    )