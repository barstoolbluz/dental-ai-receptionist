"""
Demo MVP Application for Dental AI Receptionist
This provides a working mockup with simulated responses
"""

from fastapi import FastAPI, HTTPException, Request, Form, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import os
import json
import random
import uuid
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
import asyncio

# Initialize FastAPI app for demo
app = FastAPI(
    title="Dental AI Receptionist - MVP Demo",
    description="Interactive prototype demonstrating AI receptionist capabilities",
    version="MVP 1.0"
)

# Store demo conversations in memory (would be database in production)
conversations_db = {}
appointments_db = []
metrics = {
    "total_calls": 156,
    "total_dms": 423,
    "appointments_booked": 89,
    "escalations": 12,
    "avg_response_time": 1.2
}

# Demo conversation templates
DEMO_RESPONSES = {
    "appointment_new_patient": {
        "responses": [
            "I'd be happy to help you schedule your first visit with us! As a new patient, we'll need about 60 minutes for a comprehensive exam and X-rays.",
            "I see we have openings at both our San Mateo and Redwood City locations. Which would be more convenient for you?",
            "Great! I have the following available times:\n• Tomorrow at 9:00 AM with Dr. Smith\n• Thursday at 2:00 PM with Dr. Johnson\n• Friday at 10:30 AM with Dr. Chen\n\nWhich works best for you?"
        ],
        "intent": "appointment",
        "escalate": False
    },
    "emergency_pain": {
        "responses": [
            "I understand you're in severe pain. This needs immediate attention.",
            "For severe pain with swelling, please call our emergency line right now at (650) 555-9999.",
            "Dr. Martinez is on call today and can see emergency patients. If this is life-threatening, please go to the ER immediately."
        ],
        "intent": "emergency",
        "escalate": True
    },
    "insurance_question": {
        "responses": [
            "We accept Delta Dental PPO, Cigna DPPO, MetLife PDP, Guardian, and Principal as in-network providers.",
            "For your specific Delta Dental PPO plan, most preventive services are covered at 100%, basic procedures at 80%, and major work at 50%.",
            "I can help verify your exact benefits. Would you like to schedule an appointment where we can do a complimentary benefits check?"
        ],
        "intent": "insurance",
        "escalate": False
    },
    "hours_location": {
        "responses": [
            "We have two convenient locations to serve you:\n\n📍 SAN MATEO:\n123 Main St, San Mateo, CA 94401\nMon-Thu: 8am-6pm, Fri: 8am-4pm, Sat: 9am-1pm\n\n📍 REDWOOD CITY:\n456 Oak Ave, Redwood City, CA 94063\nMon-Thu: 8am-6pm, Fri: 8am-4pm, Closed weekends",
            "Our San Mateo office also offers Saturday hours from 9am-1pm for hygiene appointments and emergencies.",
            "Both locations have free parking available. Which location would you prefer?"
        ],
        "intent": "info",
        "escalate": False
    },
    "cleaning_reminder": {
        "responses": [
            "Looking at your records, you're due for your 6-month cleaning and checkup!",
            "I can schedule that for you right now. We have openings this week:\n• Tuesday 10:00 AM\n• Wednesday 3:00 PM\n• Thursday 11:00 AM",
            "Perfect! I've scheduled your cleaning for Tuesday at 10:00 AM with Sarah, your regular hygienist. We'll send a reminder the day before."
        ],
        "intent": "appointment",
        "escalate": False
    },
    "billing_complaint": {
        "responses": [
            "I understand your concern about the billing discrepancy.",
            "I see you're questioning a charge of $350. Let me transfer you to our billing specialist who can review your account in detail.",
            "Transferring you now to Maria in our billing department. She'll be able to help resolve this immediately."
        ],
        "intent": "billing",
        "escalate": True
    }
}

# Sample conversation scenarios for demo
DEMO_SCENARIOS = [
    {
        "id": "call_001",
        "type": "voice",
        "from": "(650) 555-1234",
        "scenario": "New patient wanting to schedule first appointment",
        "template": "appointment_new_patient",
        "timestamp": "2 minutes ago"
    },
    {
        "id": "dm_001",
        "type": "instagram",
        "from": "@jenny_smith88",
        "scenario": "Asking about Saturday hours and location",
        "template": "hours_location",
        "timestamp": "5 minutes ago"
    },
    {
        "id": "call_002",
        "type": "voice",
        "from": "(415) 555-9876",
        "scenario": "Severe tooth pain, needs emergency appointment",
        "template": "emergency_pain",
        "timestamp": "8 minutes ago"
    },
    {
        "id": "dm_002",
        "type": "facebook",
        "from": "Michael Chen",
        "scenario": "Questions about insurance coverage",
        "template": "insurance_question",
        "timestamp": "12 minutes ago"
    },
    {
        "id": "call_003",
        "type": "voice",
        "from": "(650) 555-4321",
        "scenario": "Existing patient - cleaning reminder follow-up",
        "template": "cleaning_reminder",
        "timestamp": "15 minutes ago"
    },
    {
        "id": "dm_003",
        "type": "whatsapp",
        "from": "+1-650-555-8765",
        "scenario": "Billing dispute about recent crown procedure",
        "template": "billing_complaint",
        "timestamp": "18 minutes ago"
    }
]

@app.get("/", response_class=HTMLResponse)
async def demo_dashboard():
    """Main demo dashboard"""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Dental AI Receptionist - MVP Demo</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 20px;
            }
            .container {
                max-width: 1400px;
                margin: 0 auto;
            }
            .header {
                background: white;
                border-radius: 20px;
                padding: 30px;
                margin-bottom: 30px;
                box-shadow: 0 10px 30px rgba(0,0,0,0.1);
            }
            .header h1 {
                color: #2d3748;
                margin-bottom: 10px;
                font-size: 2.5em;
            }
            .header p {
                color: #718096;
                font-size: 1.1em;
            }
            .metrics {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
                margin-bottom: 30px;
            }
            .metric-card {
                background: white;
                padding: 25px;
                border-radius: 15px;
                box-shadow: 0 5px 20px rgba(0,0,0,0.1);
                text-align: center;
                transition: transform 0.3s;
            }
            .metric-card:hover {
                transform: translateY(-5px);
            }
            .metric-value {
                font-size: 2.5em;
                font-weight: bold;
                color: #667eea;
                margin-bottom: 5px;
            }
            .metric-label {
                color: #718096;
                font-size: 0.9em;
                text-transform: uppercase;
                letter-spacing: 1px;
            }
            .main-grid {
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 30px;
            }
            .panel {
                background: white;
                border-radius: 20px;
                padding: 30px;
                box-shadow: 0 10px 30px rgba(0,0,0,0.1);
            }
            .panel h2 {
                color: #2d3748;
                margin-bottom: 20px;
                font-size: 1.8em;
                border-bottom: 2px solid #e2e8f0;
                padding-bottom: 10px;
            }
            .conversation-list {
                max-height: 400px;
                overflow-y: auto;
            }
            .conversation-item {
                background: #f7fafc;
                border: 1px solid #e2e8f0;
                border-radius: 10px;
                padding: 15px;
                margin-bottom: 15px;
                cursor: pointer;
                transition: all 0.3s;
            }
            .conversation-item:hover {
                background: #edf2f7;
                transform: translateX(5px);
            }
            .conv-header {
                display: flex;
                justify-content: space-between;
                margin-bottom: 10px;
            }
            .conv-type {
                display: inline-block;
                padding: 3px 10px;
                border-radius: 15px;
                font-size: 0.8em;
                font-weight: bold;
                text-transform: uppercase;
            }
            .type-voice { background: #fed7d7; color: #c53030; }
            .type-instagram { background: #fbb6ce; color: #97266d; }
            .type-facebook { background: #bee3f8; color: #2c5282; }
            .type-whatsapp { background: #c6f6d5; color: #22543d; }
            .simulator {
                background: #f7fafc;
                border-radius: 10px;
                padding: 20px;
                margin-top: 20px;
            }
            .chat-window {
                background: white;
                border: 1px solid #e2e8f0;
                border-radius: 10px;
                height: 300px;
                overflow-y: auto;
                padding: 15px;
                margin-bottom: 15px;
            }
            .message {
                margin-bottom: 15px;
                display: flex;
                align-items: flex-start;
            }
            .message.user {
                justify-content: flex-end;
            }
            .message-bubble {
                max-width: 70%;
                padding: 12px 16px;
                border-radius: 15px;
                position: relative;
            }
            .message.ai .message-bubble {
                background: #edf2f7;
                color: #2d3748;
            }
            .message.user .message-bubble {
                background: #667eea;
                color: white;
            }
            .message-label {
                font-size: 0.8em;
                color: #718096;
                margin-bottom: 5px;
            }
            .input-group {
                display: flex;
                gap: 10px;
            }
            input[type="text"], select {
                flex: 1;
                padding: 12px;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                font-size: 1em;
            }
            button {
                padding: 12px 24px;
                background: #667eea;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
                cursor: pointer;
                transition: background 0.3s;
            }
            button:hover {
                background: #5a67d8;
            }
            .escalation-alert {
                background: #fed7d7;
                border: 1px solid #fc8181;
                color: #c53030;
                padding: 10px;
                border-radius: 8px;
                margin-top: 10px;
                display: none;
            }
            .status-indicator {
                display: inline-block;
                width: 10px;
                height: 10px;
                border-radius: 50%;
                margin-right: 5px;
                animation: pulse 2s infinite;
            }
            .status-active { background: #48bb78; }
            .status-escalated { background: #f56565; }

            @keyframes pulse {
                0% { opacity: 1; }
                50% { opacity: 0.5; }
                100% { opacity: 1; }
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🦷 Dental AI Receptionist - MVP Demo</h1>
                <p>Redwood Family Dental & Orthodontics | 24/7 Intelligent Reception Service</p>
            </div>

            <div class="metrics">
                <div class="metric-card">
                    <div class="metric-value">156</div>
                    <div class="metric-label">Calls Today</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">423</div>
                    <div class="metric-label">DMs Handled</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">89</div>
                    <div class="metric-label">Appointments Booked</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">12</div>
                    <div class="metric-label">Escalations</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">1.2s</div>
                    <div class="metric-label">Avg Response Time</div>
                </div>
                <div class="metric-card">
                    <div class="metric-value">94%</div>
                    <div class="metric-label">Resolution Rate</div>
                </div>
            </div>

            <div class="main-grid">
                <div class="panel">
                    <h2>📞 Recent Conversations</h2>
                    <div class="conversation-list" id="conversationList">
                        <!-- Conversations will be loaded here -->
                    </div>
                </div>

                <div class="panel">
                    <h2>🤖 AI Simulator</h2>
                    <div class="simulator">
                        <div style="margin-bottom: 15px;">
                            <label style="display: block; margin-bottom: 5px; color: #4a5568;">Select Channel:</label>
                            <select id="channelSelect" style="width: 100%;">
                                <option value="voice">📞 Phone Call</option>
                                <option value="instagram">📷 Instagram DM</option>
                                <option value="facebook">👤 Facebook Messenger</option>
                                <option value="whatsapp">💬 WhatsApp</option>
                            </select>
                        </div>

                        <div class="chat-window" id="chatWindow">
                            <div class="message ai">
                                <div>
                                    <div class="message-label">AI Receptionist</div>
                                    <div class="message-bubble">
                                        Hello! Thank you for contacting Redwood Family Dental. How can I help you today?
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div class="escalation-alert" id="escalationAlert">
                            ⚠️ This conversation would be escalated to human staff
                        </div>

                        <div class="input-group">
                            <input type="text" id="messageInput" placeholder="Type your message..."
                                onkeypress="if(event.key==='Enter') sendMessage()">
                            <button onclick="sendMessage()">Send</button>
                        </div>

                        <div style="margin-top: 15px;">
                            <label style="display: block; margin-bottom: 10px; color: #4a5568;">Quick Scenarios:</label>
                            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                                <button onclick="loadScenario('appointment')" style="background: #4299e1;">
                                    📅 Book Appointment
                                </button>
                                <button onclick="loadScenario('emergency')" style="background: #f56565;">
                                    🚨 Emergency
                                </button>
                                <button onclick="loadScenario('insurance')" style="background: #48bb78;">
                                    💳 Insurance Question
                                </button>
                                <button onclick="loadScenario('hours')" style="background: #ed8936;">
                                    🕐 Hours & Location
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <div class="panel" style="margin-top: 30px;">
                <h2>📊 Live Activity Feed</h2>
                <div id="activityFeed" style="max-height: 200px; overflow-y: auto;">
                    <!-- Activity will be shown here -->
                </div>
            </div>
        </div>

        <script>
            let conversationHistory = [];

            // Load recent conversations
            async function loadConversations() {
                const response = await fetch('/api/demo/conversations');
                const conversations = await response.json();

                const listHtml = conversations.map(conv => `
                    <div class="conversation-item" onclick="viewConversation('${conv.id}')">
                        <div class="conv-header">
                            <span>
                                <span class="status-indicator ${conv.escalated ? 'status-escalated' : 'status-active'}"></span>
                                <strong>${conv.from}</strong>
                            </span>
                            <span class="conv-type type-${conv.type}">${conv.type}</span>
                        </div>
                        <div style="color: #718096; font-size: 0.9em;">
                            ${conv.scenario}
                        </div>
                        <div style="color: #a0aec0; font-size: 0.8em; margin-top: 5px;">
                            ${conv.timestamp}
                        </div>
                    </div>
                `).join('');

                document.getElementById('conversationList').innerHTML = listHtml;
            }

            // Send message in simulator
            async function sendMessage() {
                const input = document.getElementById('messageInput');
                const message = input.value.trim();
                if (!message) return;

                const chatWindow = document.getElementById('chatWindow');
                const channel = document.getElementById('channelSelect').value;

                // Add user message
                chatWindow.innerHTML += `
                    <div class="message user">
                        <div>
                            <div class="message-label">You</div>
                            <div class="message-bubble">${message}</div>
                        </div>
                    </div>
                `;

                input.value = '';

                // Get AI response
                const response = await fetch('/api/demo/chat', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({message, channel})
                });

                const data = await response.json();

                // Add AI response
                setTimeout(() => {
                    chatWindow.innerHTML += `
                        <div class="message ai">
                            <div>
                                <div class="message-label">AI Receptionist</div>
                                <div class="message-bubble">${data.response}</div>
                            </div>
                        </div>
                    `;

                    if (data.escalated) {
                        document.getElementById('escalationAlert').style.display = 'block';
                    }

                    chatWindow.scrollTop = chatWindow.scrollHeight;
                    updateActivityFeed(message, data.response, channel);
                }, 800);

                chatWindow.scrollTop = chatWindow.scrollHeight;
            }

            // Load predefined scenario
            async function loadScenario(type) {
                const scenarios = {
                    'appointment': "I need to schedule an appointment for a cleaning",
                    'emergency': "I have severe tooth pain and swelling",
                    'insurance': "Do you accept Delta Dental insurance?",
                    'hours': "What are your hours and locations?"
                };

                document.getElementById('messageInput').value = scenarios[type];
                sendMessage();
            }

            // Update activity feed
            function updateActivityFeed(userMsg, aiResponse, channel) {
                const feed = document.getElementById('activityFeed');
                const time = new Date().toLocaleTimeString();

                feed.innerHTML = `
                    <div style="padding: 10px; border-bottom: 1px solid #e2e8f0;">
                        <div style="color: #718096; font-size: 0.8em;">${time} - ${channel}</div>
                        <div style="margin-top: 5px;">
                            <strong>User:</strong> ${userMsg.substring(0, 50)}...
                        </div>
                        <div style="color: #4a5568;">
                            <strong>AI:</strong> ${aiResponse.substring(0, 50)}...
                        </div>
                    </div>
                ` + feed.innerHTML;
            }

            // View conversation details
            function viewConversation(id) {
                // In production, this would load the full conversation
                alert(`Loading conversation ${id}...\\n\\nThis would show the full conversation history, transcripts, and actions taken.`);
            }

            // Initialize
            loadConversations();
            setInterval(loadConversations, 10000); // Refresh every 10 seconds

            // Simulate live updates
            setInterval(() => {
                const metrics = document.querySelectorAll('.metric-value');
                metrics[0].textContent = parseInt(metrics[0].textContent) + Math.floor(Math.random() * 3);
                metrics[1].textContent = parseInt(metrics[1].textContent) + Math.floor(Math.random() * 5);
                if (Math.random() > 0.7) {
                    metrics[2].textContent = parseInt(metrics[2].textContent) + 1;
                }
            }, 5000);
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html)

@app.get("/api/demo/conversations")
async def get_demo_conversations():
    """Return demo conversation list"""
    conversations = []
    for scenario in DEMO_SCENARIOS:
        template = DEMO_RESPONSES.get(scenario["template"], {})
        conversations.append({
            "id": scenario["id"],
            "type": scenario["type"],
            "from": scenario["from"],
            "scenario": scenario["scenario"],
            "timestamp": scenario["timestamp"],
            "escalated": template.get("escalate", False)
        })
    return conversations

@app.post("/api/demo/chat")
async def demo_chat(request: Dict[str, Any]):
    """Simulate AI chat response"""
    message = request.get("message", "").lower()
    channel = request.get("channel", "voice")

    # Determine intent and response
    response_data = {
        "response": "",
        "intent": "general",
        "escalated": False
    }

    # Check for keywords and select appropriate response
    if any(word in message for word in ["appointment", "schedule", "book", "cleaning", "exam"]):
        if "new patient" in message or "first time" in message or "first visit" in message:
            template = DEMO_RESPONSES["appointment_new_patient"]
        else:
            template = DEMO_RESPONSES["cleaning_reminder"]
    elif any(word in message for word in ["pain", "emergency", "urgent", "swelling", "bleeding"]):
        template = DEMO_RESPONSES["emergency_pain"]
    elif any(word in message for word in ["insurance", "coverage", "delta dental", "cigna"]):
        template = DEMO_RESPONSES["insurance_question"]
    elif any(word in message for word in ["hours", "open", "location", "address", "where"]):
        template = DEMO_RESPONSES["hours_location"]
    elif any(word in message for word in ["bill", "charge", "payment", "cost", "price"]):
        if any(word in message for word in ["dispute", "wrong", "error", "mistake"]):
            template = DEMO_RESPONSES["billing_complaint"]
        else:
            template = DEMO_RESPONSES["insurance_question"]
    else:
        # Default response
        template = {
            "responses": [
                "I'd be happy to help you with that. Could you tell me more about what you need?",
                "Let me look into that for you. Are you an existing patient with us?",
                "I can definitely assist with that. Would you prefer our San Mateo or Redwood City location?"
            ],
            "intent": "general",
            "escalate": False
        }

    # Select a response from the template
    response_data["response"] = random.choice(template["responses"])
    response_data["intent"] = template["intent"]
    response_data["escalated"] = template["escalate"]

    # Add channel-specific formatting
    if channel == "voice":
        response_data["response"] = response_data["response"].replace("\\n", " ")

    return response_data

@app.post("/api/demo/appointment")
async def book_demo_appointment(request: Dict[str, Any]):
    """Simulate appointment booking"""
    appointment = {
        "id": str(uuid.uuid4()),
        "patient": request.get("patient", "Demo Patient"),
        "type": request.get("type", "Cleaning"),
        "location": request.get("location", "San Mateo"),
        "datetime": request.get("datetime", "Tomorrow at 2:00 PM"),
        "provider": random.choice(["Dr. Smith", "Dr. Johnson", "Dr. Chen", "Dr. Martinez"]),
        "status": "confirmed"
    }
    appointments_db.append(appointment)

    return {
        "success": True,
        "appointment": appointment,
        "message": f"Appointment confirmed for {appointment['datetime']} at our {appointment['location']} location with {appointment['provider']}"
    }

@app.get("/api/demo/metrics")
async def get_demo_metrics():
    """Return current metrics"""
    return metrics

@app.get("/api/demo/test-scenarios")
async def test_scenarios():
    """Interactive test scenarios page"""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Test Scenarios - Dental AI Receptionist</title>
        <style>
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                max-width: 1200px;
                margin: 40px auto;
                padding: 20px;
                background: #f7fafc;
            }
            h1 { color: #2d3748; }
            .scenario-card {
                background: white;
                border-radius: 10px;
                padding: 20px;
                margin: 20px 0;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }
            .scenario-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 15px;
            }
            .scenario-title {
                font-size: 1.2em;
                font-weight: bold;
                color: #2d3748;
            }
            .scenario-type {
                padding: 5px 15px;
                border-radius: 20px;
                font-size: 0.9em;
                font-weight: bold;
            }
            .type-success { background: #c6f6d5; color: #22543d; }
            .type-escalate { background: #fed7d7; color: #c53030; }
            .conversation {
                background: #f7fafc;
                border-radius: 8px;
                padding: 15px;
                margin: 10px 0;
            }
            .message { margin: 10px 0; }
            .user-msg {
                background: #667eea;
                color: white;
                padding: 10px 15px;
                border-radius: 10px;
                display: inline-block;
                max-width: 70%;
                margin-left: 30%;
            }
            .ai-msg {
                background: #e2e8f0;
                color: #2d3748;
                padding: 10px 15px;
                border-radius: 10px;
                display: inline-block;
                max-width: 70%;
            }
            .test-button {
                background: #667eea;
                color: white;
                padding: 10px 20px;
                border: none;
                border-radius: 8px;
                cursor: pointer;
                font-weight: bold;
            }
            .test-button:hover { background: #5a67d8; }
            .result {
                margin-top: 15px;
                padding: 15px;
                background: #edf2f7;
                border-radius: 8px;
                display: none;
            }
        </style>
    </head>
    <body>
        <h1>🧪 Test Scenarios - Dental AI Receptionist</h1>

        <div class="scenario-card">
            <div class="scenario-header">
                <span class="scenario-title">Scenario 1: New Patient Appointment</span>
                <span class="scenario-type type-success">Auto-Handled</span>
            </div>
            <div class="conversation">
                <div class="message"><div class="user-msg">Hi, I'd like to schedule my first appointment</div></div>
                <div class="message"><div class="ai-msg">I'd be happy to help you schedule your first visit! As a new patient, we'll need about 60 minutes for a comprehensive exam and X-rays. Do you prefer our San Mateo or Redwood City location?</div></div>
                <div class="message"><div class="user-msg">San Mateo would be better for me</div></div>
                <div class="message"><div class="ai-msg">Perfect! I have these available times at our San Mateo office:<br>• Tomorrow at 9:00 AM with Dr. Smith<br>• Thursday at 2:00 PM with Dr. Johnson<br>• Friday at 10:30 AM with Dr. Chen<br><br>Which works best for you?</div></div>
                <div class="message"><div class="user-msg">Thursday at 2pm sounds good</div></div>
                <div class="message"><div class="ai-msg">Excellent! I've scheduled your new patient exam for Thursday at 2:00 PM with Dr. Johnson at our San Mateo location. You'll receive a confirmation text and email with intake forms to complete before your visit. We look forward to seeing you!</div></div>
            </div>
            <button class="test-button" onclick="testScenario(1)">Test This Scenario</button>
            <div id="result1" class="result"></div>
        </div>

        <div class="scenario-card">
            <div class="scenario-header">
                <span class="scenario-title">Scenario 2: Dental Emergency</span>
                <span class="scenario-type type-escalate">Escalated</span>
            </div>
            <div class="conversation">
                <div class="message"><div class="user-msg">I have severe pain and my face is swollen</div></div>
                <div class="message"><div class="ai-msg">I understand you're in severe pain with facial swelling. This needs immediate attention. Please call our emergency line right now at (650) 555-9999. Dr. Martinez is on call today.</div></div>
                <div class="message"><div class="user-msg">Is this serious? Should I go to the ER?</div></div>
                <div class="message"><div class="ai-msg">Facial swelling with severe pain can indicate a serious infection. If you have fever, difficulty swallowing, or trouble breathing, go to the ER immediately. Otherwise, call our emergency line now - we can see you today.</div></div>
            </div>
            <button class="test-button" onclick="testScenario(2)">Test This Scenario</button>
            <div id="result2" class="result"></div>
        </div>

        <div class="scenario-card">
            <div class="scenario-header">
                <span class="scenario-title">Scenario 3: Insurance Verification</span>
                <span class="scenario-type type-success">Auto-Handled</span>
            </div>
            <div class="conversation">
                <div class="message"><div class="user-msg">Do you take Delta Dental PPO?</div></div>
                <div class="message"><div class="ai-msg">Yes, we're in-network with Delta Dental PPO! We also accept Cigna DPPO, MetLife PDP, Guardian, and Principal.</div></div>
                <div class="message"><div class="user-msg">What's typically covered?</div></div>
                <div class="message"><div class="ai-msg">With Delta Dental PPO, typically: preventive care (cleanings, x-rays) is covered at 100%, basic procedures (fillings) at 80%, and major work (crowns, bridges) at 50%. We can verify your specific benefits when you schedule.</div></div>
            </div>
            <button class="test-button" onclick="testScenario(3)">Test This Scenario</button>
            <div id="result3" class="result"></div>
        </div>

        <div class="scenario-card">
            <div class="scenario-header">
                <span class="scenario-title">Scenario 4: Billing Dispute</span>
                <span class="scenario-type type-escalate">Escalated</span>
            </div>
            <div class="conversation">
                <div class="message"><div class="user-msg">I was charged $450 but my insurance should have covered more</div></div>
                <div class="message"><div class="ai-msg">I understand your concern about the billing discrepancy. Let me transfer you to Maria in our billing department who can review your account and insurance coverage in detail.</div></div>
                <div class="message"><div class="ai-msg">[SYSTEM: Transferring to billing specialist...]</div></div>
            </div>
            <button class="test-button" onclick="testScenario(4)">Test This Scenario</button>
            <div id="result4" class="result"></div>
        </div>

        <div class="scenario-card">
            <div class="scenario-header">
                <span class="scenario-title">Scenario 5: Multi-Language Support</span>
                <span class="scenario-type type-success">Auto-Handled</span>
            </div>
            <div class="conversation">
                <div class="message"><div class="user-msg">Hablan español?</div></div>
                <div class="message"><div class="ai-msg">¡Sí! Hablamos español. ¿En qué puedo ayudarle hoy?</div></div>
                <div class="message"><div class="user-msg">Necesito una cita para limpieza</div></div>
                <div class="message"><div class="ai-msg">Con mucho gusto le ayudo a programar su limpieza dental. ¿Prefiere nuestra oficina de San Mateo o Redwood City?</div></div>
            </div>
            <button class="test-button" onclick="testScenario(5)">Test This Scenario</button>
            <div id="result5" class="result"></div>
        </div>

        <script>
            async function testScenario(id) {
                const resultDiv = document.getElementById('result' + id);
                resultDiv.style.display = 'block';
                resultDiv.innerHTML = 'Testing scenario...';

                // Simulate API call
                setTimeout(() => {
                    const results = {
                        1: '✅ Test Passed: Appointment successfully booked. Confirmation sent to patient.',
                        2: '✅ Test Passed: Emergency identified and escalated to on-call dentist.',
                        3: '✅ Test Passed: Insurance information provided accurately.',
                        4: '✅ Test Passed: Billing dispute escalated to appropriate department.',
                        5: '✅ Test Passed: Spanish language support activated successfully.'
                    };

                    resultDiv.innerHTML = results[id] + '<br><br>' +
                        '<strong>Response Time:</strong> 0.8 seconds<br>' +
                        '<strong>Confidence Score:</strong> 96%<br>' +
                        '<strong>Actions Taken:</strong> ' + (id === 2 || id === 4 ? 'Escalated to human' : 'Handled automatically');
                }, 1000);
            }
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html)

if __name__ == "__main__":
    import uvicorn
    print("Starting Dental AI Receptionist MVP Demo...")
    print("Open http://localhost:8080 in your browser")
    print("Test scenarios available at http://localhost:8080/api/demo/test-scenarios")
    uvicorn.run(app, host="0.0.0.0", port=8080)