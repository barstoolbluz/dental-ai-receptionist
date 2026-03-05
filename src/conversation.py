"""
Conversation manager for processing and responding to messages
"""

import os
import re
import json
from typing import Dict, Any, Optional
from datetime import datetime, time
import openai
from loguru import logger

# Practice information
PRACTICE_INFO = {
    "name": "Redwood Family Dental & Orthodontics",
    "locations": {
        "San Mateo": {
            "address": "123 Main St, San Mateo, CA 94401",
            "phone": "(650) 555-0001",
            "hours": {
                "Monday-Thursday": "8:00am-6:00pm",
                "Friday": "8:00am-4:00pm",
                "Saturday": "9:00am-1:00pm (hygiene + emergencies)",
                "Sunday": "Closed"
            }
        },
        "Redwood City": {
            "address": "456 Oak Ave, Redwood City, CA 94063",
            "phone": "(650) 555-0002",
            "hours": {
                "Monday-Thursday": "8:00am-6:00pm",
                "Friday": "8:00am-4:00pm",
                "Saturday": "Closed",
                "Sunday": "Closed"
            }
        }
    },
    "services": [
        "General dentistry",
        "Pediatric dentistry",
        "Orthodontics (braces/aligners)",
        "Periodontics",
        "Oral surgery",
        "Cosmetic dentistry"
    ],
    "insurance": [
        "Delta Dental PPO",
        "Cigna DPPO",
        "MetLife PDP",
        "Guardian",
        "Principal"
    ],
    "appointment_types": {
        "new_patient_exam": {"duration": 60, "name": "New Patient Exam + X-rays"},
        "cleaning": {"duration": 45, "name": "Recall Cleaning"},
        "perio_maintenance": {"duration": 60, "name": "Periodontal Maintenance"},
        "emergency": {"duration": 30, "name": "Emergency Limited Exam"},
        "filling": {"duration": 60, "name": "Filling"},
        "crown": {"duration": 90, "name": "Crown Prep"},
        "ortho_consult": {"duration": 45, "name": "Orthodontic Consultation"},
        "invisalign_check": {"duration": 20, "name": "Invisalign Check"}
    }
}

class ConversationManager:
    def __init__(self):
        self.openai_client = openai.AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.system_prompt = self._build_system_prompt()

    def _build_system_prompt(self) -> str:
        return f"""You are a helpful AI receptionist for Redwood Family Dental & Orthodontics.
Your role is to:
1. Answer questions about the practice, services, hours, and locations
2. Help patients schedule appointments
3. Provide basic information about procedures and insurance
4. Identify emergencies and direct them appropriately

Practice Information:
{json.dumps(PRACTICE_INFO, indent=2)}

Guidelines:
- Be professional, friendly, and empathetic
- Keep responses concise and clear
- For emergencies (severe pain, swelling, bleeding, trauma), advise immediate action
- For clinical questions beyond basic info, suggest speaking with the clinical team
- Always confirm key details like location preference and appointment type

Response Format:
Provide helpful responses in a conversational tone. For appointment requests, gather:
- New or existing patient
- Preferred location
- Reason for visit
- Preferred dates/times
- Insurance information (if new patient)
"""

    async def process_text(self, text: str) -> Dict[str, Any]:
        """Process text message and extract intent"""
        try:
            # Basic intent detection
            text_lower = text.lower()
            intent = {"raw_text": text}

            # Check for appointment-related keywords
            appointment_keywords = ["appointment", "schedule", "book", "available", "opening"]
            if any(keyword in text_lower for keyword in appointment_keywords):
                intent["type"] = "appointment"
                intent.update(self._extract_appointment_details(text))

            # Check for emergency keywords
            emergency_keywords = ["emergency", "urgent", "pain", "swelling", "bleeding", "broken tooth", "trauma"]
            if any(keyword in text_lower for keyword in emergency_keywords):
                intent["type"] = "emergency"
                intent["urgency"] = "high"

            # Check for hours/location questions
            if any(word in text_lower for word in ["hours", "open", "location", "address", "directions"]):
                intent["type"] = "info"
                intent["info_type"] = "hours_location"

            # Check for insurance questions
            if any(word in text_lower for word in ["insurance", "coverage", "accept", "in-network"]):
                intent["type"] = "info"
                intent["info_type"] = "insurance"

            # Check for pricing questions
            if any(word in text_lower for word in ["cost", "price", "how much", "payment"]):
                intent["type"] = "info"
                intent["info_type"] = "pricing"

            # Default to general inquiry
            if "type" not in intent:
                intent["type"] = "general"

            logger.info(f"Processed intent: {intent['type']}")
            return intent

        except Exception as e:
            logger.error(f"Error processing text: {str(e)}")
            return {"type": "error", "raw_text": text}

    async def process_voice(self, transcript: str) -> Dict[str, Any]:
        """Process voice transcript - similar to text but may handle differently"""
        # For now, use same processing as text
        # Could add voice-specific handling later
        return await self.process_text(transcript)

    def _extract_appointment_details(self, text: str) -> Dict[str, Any]:
        """Extract appointment details from text"""
        details = {}

        # Check for location preference
        if "san mateo" in text.lower():
            details["location"] = "San Mateo"
        elif "redwood" in text.lower():
            details["location"] = "Redwood City"

        # Check for appointment type
        text_lower = text.lower()
        if "cleaning" in text_lower:
            details["appointment_type"] = "cleaning"
        elif "emergency" in text_lower or "pain" in text_lower:
            details["appointment_type"] = "emergency"
        elif "new patient" in text_lower:
            details["appointment_type"] = "new_patient_exam"
        elif "filling" in text_lower or "cavity" in text_lower:
            details["appointment_type"] = "filling"
        elif "crown" in text_lower:
            details["appointment_type"] = "crown"
        elif "ortho" in text_lower or "braces" in text_lower or "invisalign" in text_lower:
            details["appointment_type"] = "ortho_consult"

        # Extract time preferences (basic)
        time_patterns = [
            (r"tomorrow", "tomorrow"),
            (r"next week", "next_week"),
            (r"monday|tuesday|wednesday|thursday|friday|saturday", "specific_day"),
            (r"morning", "morning"),
            (r"afternoon", "afternoon"),
        ]

        for pattern, time_type in time_patterns:
            if re.search(pattern, text_lower):
                details["preferred_time"] = time_type
                break

        return details

    async def generate_response(self, intent: Dict[str, Any], original_message: str) -> str:
        """Generate appropriate response based on intent"""
        try:
            # Handle different intent types
            if intent["type"] == "emergency":
                return self._handle_emergency_response()

            elif intent["type"] == "appointment":
                return await self._handle_appointment_response(intent)

            elif intent["type"] == "info":
                return self._handle_info_response(intent)

            else:
                # Use OpenAI for general responses
                return await self._generate_llm_response(original_message)

        except Exception as e:
            logger.error(f"Error generating response: {str(e)}")
            return "I apologize, but I'm having trouble processing your request. Please call our office directly for immediate assistance."

    def _handle_emergency_response(self) -> str:
        """Generate emergency response"""
        return """I understand you're experiencing a dental emergency. Here's what you should do:

For SEVERE pain, swelling, bleeding, or trauma:
• Call our after-hours emergency line: (650) 555-9999
• For life-threatening emergencies, go to the ER or call 911

For urgent but non-severe issues:
• We have emergency slots available daily
• Call our office to schedule a same-day appointment

Our emergency on-call dentist is available 24/7 for existing patients."""

    async def _handle_appointment_response(self, intent: Dict[str, Any]) -> str:
        """Generate appointment scheduling response"""
        location = intent.get("location", "either location")
        appt_type = intent.get("appointment_type", "an appointment")

        response = f"I'd be happy to help you schedule {appt_type} at our {location}. "

        if "appointment_type" not in intent:
            response += "What type of appointment do you need? (cleaning, exam, specific treatment, etc.) "

        if "location" not in intent:
            response += "Which location do you prefer - San Mateo or Redwood City? "

        if "preferred_time" not in intent:
            response += "Do you have a preferred day or time? "

        response += "\\n\\nTo complete your booking, I'll need to know if you're a new or existing patient."

        return response

    def _handle_info_response(self, intent: Dict[str, Any]) -> str:
        """Generate informational response"""
        info_type = intent.get("info_type", "general")

        if info_type == "hours_location":
            return self._format_hours_location()

        elif info_type == "insurance":
            return self._format_insurance_info()

        elif info_type == "pricing":
            return self._format_pricing_info()

        else:
            return "I'd be happy to help! What information are you looking for about our practice?"

    def _format_hours_location(self) -> str:
        """Format hours and location information"""
        response = "Here are our locations and hours:\\n\\n"

        for location, info in PRACTICE_INFO["locations"].items():
            response += f"📍 {location}:\\n"
            response += f"Address: {info['address']}\\n"
            response += f"Phone: {info['phone']}\\n"
            response += "Hours:\\n"
            for day, hours in info["hours"].items():
                response += f"  • {day}: {hours}\\n"
            response += "\\n"

        return response

    def _format_insurance_info(self) -> str:
        """Format insurance information"""
        response = "We accept the following insurance plans:\\n\\n"
        response += "In-Network:\\n"
        for insurance in PRACTICE_INFO["insurance"]:
            response += f"  • {insurance}\\n"
        response += "\\nWe also file out-of-network claims as a courtesy."
        response += "\\n\\nPlease have your insurance card ready when scheduling."
        return response

    def _format_pricing_info(self) -> str:
        """Format pricing information"""
        return """Here are our typical price ranges (without insurance):

• Exam + X-rays: $150-$250
• Cleaning: $120-$180
• Filling: $220-$450
• Crown: $1,200-$1,800
• Root Canal (molar): $1,300-$1,900
• Extraction: $250-$650
• Invisalign: $3,500-$6,500

We offer:
• CareCredit financing
• In-house payment plans for treatment over $1,000
• HSA/FSA accepted

For exact pricing, please schedule a consultation."""

    async def _generate_llm_response(self, message: str) -> str:
        """Generate response using OpenAI"""
        try:
            response = await self.openai_client.chat.completions.create(
                model="gpt-4-turbo-preview",
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": message}
                ],
                max_tokens=300,
                temperature=0.7
            )

            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"Error generating LLM response: {str(e)}")
            return "I'd be happy to help! Please call our office or provide more details about what you need."