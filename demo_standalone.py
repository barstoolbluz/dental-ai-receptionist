#!/usr/bin/env python3
"""
Standalone Demo - Works without any external dependencies
Just needs Python 3.8+
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import random
import uuid
from datetime import datetime, timedelta
from urllib.parse import urlparse, parse_qs
import re

# Demo data
PRACTICE_INFO = {
    "name": "Redwood Family Dental & Orthodontics",
    "locations": {
        "San Mateo": {
            "address": "123 Main St, San Mateo, CA 94401",
            "phone": "(650) 555-0001",
            "hours": "Mon-Thu: 8am-6pm, Fri: 8am-4pm, Sat: 9am-1pm"
        },
        "Redwood City": {
            "address": "456 Oak Ave, Redwood City, CA 94063",
            "phone": "(650) 555-0002",
            "hours": "Mon-Thu: 8am-6pm, Fri: 8am-4pm"
        }
    }
}

DEMO_RESPONSES = {
    "appointment": [
        "I'd be happy to help you schedule an appointment! Are you a new or existing patient?",
        "Perfect! I have openings tomorrow at 9 AM, Thursday at 2 PM, or Friday at 10:30 AM. Which works best?",
        "Great! I've scheduled your appointment. You'll receive a confirmation text shortly."
    ],
    "emergency": [
        "I understand you're in pain. For severe pain or swelling, please call our emergency line at (650) 555-9999.",
        "Dr. Martinez is on call today and can see emergency patients. If this is life-threatening, please go to the ER."
    ],
    "insurance": [
        "We accept Delta Dental PPO, Cigna, MetLife, Guardian, and Principal insurance.",
        "Most preventive care is covered 100%, basic procedures 80%, and major work 50% with in-network insurance."
    ],
    "hours": [
        f"San Mateo: {PRACTICE_INFO['locations']['San Mateo']['hours']}\\n"
        f"Redwood City: {PRACTICE_INFO['locations']['Redwood City']['hours']}"
    ]
}

class DemoHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(self.get_html().encode())
        elif self.path == '/api/chat':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            response = {"status": "ready"}
            self.wfile.write(json.dumps(response).encode())
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == '/api/chat':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode())

            message = data.get('message', '').lower()

            # Determine response type
            if any(word in message for word in ['appointment', 'schedule', 'book']):
                responses = DEMO_RESPONSES['appointment']
                escalate = False
                intent = "appointment"
            elif any(word in message for word in ['pain', 'emergency', 'urgent']):
                responses = DEMO_RESPONSES['emergency']
                escalate = True
                intent = "emergency"
            elif any(word in message for word in ['insurance', 'coverage']):
                responses = DEMO_RESPONSES['insurance']
                escalate = False
                intent = "insurance"
            elif any(word in message for word in ['hours', 'open', 'location']):
                responses = DEMO_RESPONSES['hours']
                escalate = False
                intent = "info"
            else:
                responses = ["I can help with appointments, insurance, hours, and emergencies. What do you need?"]
                escalate = False
                intent = "general"

            response = {
                "response": random.choice(responses),
                "escalated": escalate,
                "intent": intent
            }

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())

    def log_message(self, format, *args):
        pass  # Suppress console logging

    def get_html(self):
        return '''<!DOCTYPE html>
<html>
<head>
    <title>Dental AI Receptionist - Demo</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container { max-width: 1200px; margin: 0 auto; }
        .header {
            background: white;
            border-radius: 20px;
            padding: 30px;
            margin-bottom: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }
        h1 { color: #2d3748; margin-bottom: 10px; }
        .subtitle { color: #718096; font-size: 1.1em; }
        .metrics {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .metric {
            background: white;
            padding: 20px;
            border-radius: 15px;
            text-align: center;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }
        .metric-value {
            font-size: 2em;
            font-weight: bold;
            color: #667eea;
        }
        .metric-label {
            color: #718096;
            font-size: 0.9em;
            margin-top: 5px;
        }
        .chat-container {
            background: white;
            border-radius: 20px;
            padding: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }
        .chat-window {
            background: #f7fafc;
            border-radius: 10px;
            height: 400px;
            overflow-y: auto;
            padding: 20px;
            margin-bottom: 20px;
        }
        .message {
            margin-bottom: 15px;
            animation: fadeIn 0.3s;
        }
        .message.user {
            text-align: right;
        }
        .message-bubble {
            display: inline-block;
            max-width: 70%;
            padding: 12px 18px;
            border-radius: 18px;
        }
        .message.ai .message-bubble {
            background: #e2e8f0;
            color: #2d3748;
        }
        .message.user .message-bubble {
            background: #667eea;
            color: white;
        }
        .input-area {
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
        }
        input {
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
            cursor: pointer;
            font-weight: bold;
        }
        button:hover { background: #5a67d8; }
        .scenarios {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 10px;
        }
        .scenario-btn {
            padding: 10px;
            background: #4299e1;
            font-size: 0.9em;
        }
        .scenario-btn.emergency { background: #f56565; }
        .scenario-btn.info { background: #48bb78; }
        .escalation-notice {
            background: #fed7d7;
            color: #c53030;
            padding: 10px;
            border-radius: 8px;
            margin-top: 10px;
            display: none;
        }
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(10px); }
            to { opacity: 1; transform: translateY(0); }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🦷 Dental AI Receptionist Demo</h1>
            <div class="subtitle">Redwood Family Dental & Orthodontics - MVP Prototype</div>
        </div>

        <div class="metrics">
            <div class="metric">
                <div class="metric-value" id="calls">156</div>
                <div class="metric-label">Calls Today</div>
            </div>
            <div class="metric">
                <div class="metric-value" id="dms">423</div>
                <div class="metric-label">DMs Handled</div>
            </div>
            <div class="metric">
                <div class="metric-value" id="appts">89</div>
                <div class="metric-label">Appointments</div>
            </div>
            <div class="metric">
                <div class="metric-value">1.2s</div>
                <div class="metric-label">Avg Response</div>
            </div>
            <div class="metric">
                <div class="metric-value">94%</div>
                <div class="metric-label">Resolution Rate</div>
            </div>
        </div>

        <div class="chat-container">
            <h2 style="margin-bottom: 20px;">💬 Test the AI Receptionist</h2>

            <div class="chat-window" id="chat">
                <div class="message ai">
                    <div class="message-bubble">
                        Hello! Welcome to Redwood Family Dental. How can I help you today?
                    </div>
                </div>
            </div>

            <div class="escalation-notice" id="escalation">
                ⚠️ This conversation would be escalated to human staff
            </div>

            <div class="input-area">
                <input type="text" id="input" placeholder="Type your message..."
                       onkeypress="if(event.key==='Enter') sendMessage()">
                <button onclick="sendMessage()">Send</button>
            </div>

            <div style="margin-bottom: 10px;">
                <strong>Quick Test Scenarios:</strong>
            </div>
            <div class="scenarios">
                <button class="scenario-btn" onclick="testScenario('appointment')">
                    📅 Book Appointment
                </button>
                <button class="scenario-btn emergency" onclick="testScenario('emergency')">
                    🚨 Emergency
                </button>
                <button class="scenario-btn info" onclick="testScenario('insurance')">
                    💳 Insurance
                </button>
                <button class="scenario-btn info" onclick="testScenario('hours')">
                    🕐 Hours & Location
                </button>
            </div>
        </div>
    </div>

    <script>
        async function sendMessage() {
            const input = document.getElementById('input');
            const message = input.value.trim();
            if (!message) return;

            // Add user message
            const chat = document.getElementById('chat');
            chat.innerHTML += `
                <div class="message user">
                    <div class="message-bubble">${message}</div>
                </div>
            `;

            input.value = '';

            // Get AI response
            try {
                const response = await fetch('/api/chat', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({message})
                });

                const data = await response.json();

                // Add AI response
                setTimeout(() => {
                    chat.innerHTML += `
                        <div class="message ai">
                            <div class="message-bubble">${data.response}</div>
                        </div>
                    `;

                    if (data.escalated) {
                        document.getElementById('escalation').style.display = 'block';
                    } else {
                        document.getElementById('escalation').style.display = 'none';
                    }

                    chat.scrollTop = chat.scrollHeight;

                    // Update metrics
                    if (data.intent === 'appointment') {
                        document.getElementById('appts').textContent =
                            parseInt(document.getElementById('appts').textContent) + 1;
                    }
                }, 500);
            } catch (e) {
                console.error(e);
            }
        }

        function testScenario(type) {
            const scenarios = {
                'appointment': 'I need to schedule a cleaning appointment',
                'emergency': 'I have severe tooth pain and swelling',
                'insurance': 'Do you accept Delta Dental insurance?',
                'hours': 'What are your hours and locations?'
            };
            document.getElementById('input').value = scenarios[type];
            sendMessage();
        }

        // Simulate live metrics
        setInterval(() => {
            const calls = document.getElementById('calls');
            const dms = document.getElementById('dms');
            calls.textContent = parseInt(calls.textContent) + Math.floor(Math.random() * 3);
            dms.textContent = parseInt(dms.textContent) + Math.floor(Math.random() * 5);
        }, 5000);
    </script>
</body>
</html>'''

def run_server():
    port = 8080
    server = HTTPServer(('localhost', port), DemoHandler)
    print(f'''
    ╔════════════════════════════════════════════════════════╗
    ║   🦷 Dental AI Receptionist - MVP Demo                ║
    ║                                                        ║
    ║   Redwood Family Dental & Orthodontics                ║
    ╠════════════════════════════════════════════════════════╣
    ║                                                        ║
    ║   Demo running at: http://localhost:{port}           ║
    ║                                                        ║
    ║   Test these scenarios:                               ║
    ║   • "I need to schedule an appointment"               ║
    ║   • "I have severe tooth pain"                        ║
    ║   • "Do you accept my insurance?"                     ║
    ║   • "What are your hours?"                            ║
    ║                                                        ║
    ║   Press Ctrl+C to stop                                ║
    ╚════════════════════════════════════════════════════════╝
    ''')

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\\n✅ Demo stopped")
        server.shutdown()

if __name__ == '__main__':
    run_server()