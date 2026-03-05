"""
Escalation manager for determining when to transfer to human staff
"""

from typing import Dict, Any
from datetime import datetime
from loguru import logger
from .models import EscalationLog

class EscalationManager:
    def __init__(self):
        self.escalation_rules = self._define_escalation_rules()
        self.escalation_count = 0

    def _define_escalation_rules(self) -> Dict[str, Any]:
        """Define rules for when to escalate to human staff"""
        return {
            "emergency_keywords": [
                "severe pain", "unbearable pain", "can't sleep",
                "facial swelling", "fever", "pus", "abscess",
                "broken jaw", "knocked out tooth", "won't stop bleeding",
                "difficulty swallowing", "can't open mouth"
            ],
            "clinical_keywords": [
                "diagnosis", "prognosis", "treatment plan",
                "medical history", "medication interaction",
                "post-op complications", "infection signs"
            ],
            "billing_keywords": [
                "dispute", "overcharge", "wrong charge",
                "payment plan denied", "collection", "refund"
            ],
            "complaint_keywords": [
                "complaint", "unhappy", "dissatisfied", "terrible",
                "lawsuit", "malpractice", "negligence", "report"
            ],
            "complex_scheduling": [
                "multiple family members", "surgical consultation",
                "sedation", "special needs", "complex treatment"
            ],
            "specific_provider_request": [
                "speak to dr.", "talk to doctor", "specific dentist",
                "manager", "supervisor", "person in charge"
            ]
        }

    async def should_escalate(self, intent: Dict[str, Any]) -> bool:
        """
        Determine if the conversation should be escalated to human staff

        Returns:
            bool: True if escalation is needed, False otherwise
        """
        try:
            # Check intent type
            if intent.get("type") == "emergency" and intent.get("urgency") == "high":
                await self._log_escalation("voice", "emergency", intent)
                return True

            # Get the raw text to check against rules
            raw_text = intent.get("raw_text", "").lower()

            # Check emergency keywords
            if self._check_keywords(raw_text, self.escalation_rules["emergency_keywords"]):
                await self._log_escalation("content", "emergency_keywords", intent)
                return True

            # Check clinical questions
            if self._check_keywords(raw_text, self.escalation_rules["clinical_keywords"]):
                await self._log_escalation("content", "clinical_question", intent)
                return True

            # Check billing disputes
            if self._check_keywords(raw_text, self.escalation_rules["billing_keywords"]):
                # Only escalate if amount > $200 or contains strong dispute words
                if "$" in raw_text:
                    try:
                        amount = self._extract_amount(raw_text)
                        if amount > 200:
                            await self._log_escalation("content", "billing_dispute_high", intent)
                            return True
                    except:
                        pass

                if any(word in raw_text for word in ["dispute", "overcharge", "lawsuit"]):
                    await self._log_escalation("content", "billing_dispute", intent)
                    return True

            # Check complaints
            if self._check_keywords(raw_text, self.escalation_rules["complaint_keywords"]):
                await self._log_escalation("content", "complaint", intent)
                return True

            # Check complex scheduling
            if self._check_keywords(raw_text, self.escalation_rules["complex_scheduling"]):
                await self._log_escalation("content", "complex_scheduling", intent)
                return True

            # Check specific provider requests
            if self._check_keywords(raw_text, self.escalation_rules["specific_provider_request"]):
                await self._log_escalation("content", "provider_request", intent)
                return True

            # Check for repeated failed attempts (would need to track conversation history)
            if intent.get("failed_attempts", 0) >= 3:
                await self._log_escalation("interaction", "repeated_failures", intent)
                return True

            # Check sentiment if available (angry/frustrated)
            if intent.get("sentiment") == "angry" or intent.get("sentiment") == "very_negative":
                await self._log_escalation("sentiment", "negative_sentiment", intent)
                return True

            return False

        except Exception as e:
            logger.error(f"Error in escalation check: {str(e)}")
            # When in doubt, escalate to human
            return True

    def _check_keywords(self, text: str, keywords: list) -> bool:
        """Check if any keywords are present in text"""
        text_lower = text.lower()
        return any(keyword.lower() in text_lower for keyword in keywords)

    def _extract_amount(self, text: str) -> float:
        """Extract dollar amount from text"""
        import re
        # Look for dollar amounts
        pattern = r'\$?(\d+(?:,\d{3})*(?:\.\d{2})?)'
        matches = re.findall(pattern, text)
        if matches:
            # Return the highest amount found
            amounts = [float(m.replace(',', '')) for m in matches]
            return max(amounts)
        return 0

    async def _log_escalation(self, channel: str, reason: str, context: Dict[str, Any]):
        """Log escalation event"""
        try:
            contact_id = context.get("contact_id", "unknown")

            await EscalationLog.create(
                channel=channel,
                contact_id=contact_id,
                reason=reason,
                context=context
            )

            self.escalation_count += 1
            logger.info(f"Escalation logged: {reason} for {contact_id}")

        except Exception as e:
            logger.error(f"Error logging escalation: {str(e)}")

    async def get_escalation_count(self) -> int:
        """Get total escalation count"""
        return self.escalation_count

    def get_escalation_message(self, reason: str) -> str:
        """Get appropriate escalation message for the user"""
        messages = {
            "emergency": "I'm transferring you to our emergency line for immediate assistance.",
            "clinical_question": "I'll connect you with our clinical team who can better answer your medical questions.",
            "billing_dispute": "Let me transfer you to our billing department to resolve this issue.",
            "complaint": "I understand your concern. Let me connect you with a manager who can help.",
            "complex_scheduling": "This requires special coordination. Let me transfer you to our scheduling specialist.",
            "provider_request": "I'll connect you with the requested staff member.",
            "repeated_failures": "I apologize for the confusion. Let me transfer you to someone who can better assist.",
            "negative_sentiment": "I understand you're frustrated. Let me get someone who can help resolve this."
        }

        return messages.get(
            reason,
            "Let me transfer you to a team member who can better assist with your needs."
        )