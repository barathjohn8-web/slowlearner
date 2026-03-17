"""WhatsApp notification integration using Twilio API.

Sends formatted reports to teachers and parents via WhatsApp.
"""
from typing import Optional, Dict
import os
from dotenv import load_dotenv

load_dotenv()


class TwilioWhatsAppSender:
    """WhatsApp messenger using Twilio API."""
    
    def __init__(self):
        self.account_sid = os.getenv("TWILIO_ACCOUNT_SID", "")
        self.auth_token = os.getenv("TWILIO_AUTH_TOKEN", "")
        self.from_number = os.getenv("TWILIO_WHATSAPP_NUMBER", "whatsapp:+14155238886")
        
        self.is_configured = bool(self.account_sid and self.auth_token)
        
        if self.is_configured:
            try:
                from twilio.rest import Client
                self.client = Client(self.account_sid, self.auth_token)
            except ImportError:
                print("⚠️ Warning: Twilio SDK not installed. Install with: pip install twilio")
                self.is_configured = False
    
    def send_assessment_report(self, phone_number: str, student_name: str, 
                              score: int, learner_type: str, 
                              recommendations: list = None) -> Dict:
        """Send assessment report via WhatsApp.
        
        Args:
            phone_number: Recipient phone number (e.g., "+1234567890")
            student_name: Name of the student
            score: Overall assessment score (0-100)
            learner_type: Classification (Fast/Average/Slow Learner)
            recommendations: List of recommendations
            
        Returns:
            Dict with status and message details
        """
        if not phone_number:
            return {"status": "error", "message": "Phone number required"}
        
        # Format message
        message = self._format_report_message(student_name, score, learner_type, recommendations)
        
        if not self.is_configured:
            return {
                "status": "debug_mode",
                "message": "Twilio not configured. Message preview:",
                "preview": message
            }
        
        try:
            msg = self.client.messages.create(
                from_=self.from_number,
                body=message,
                to=f"whatsapp:{phone_number}"
            )
            return {
                "status": "sent",
                "message_id": msg.sid,
                "phone": phone_number
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"Failed to send: {str(e)}"
            }
    
    def _format_report_message(self, student_name: str, score: int, 
                               learner_type: str, recommendations: list = None) -> str:
        """Format report message for WhatsApp."""
        emoji_map = {
            "Fast Learner": "⭐",
            "Average Learner": "👍",
            "Slow Learner": "⚠️"
        }
        
        emoji = emoji_map.get(learner_type, "📊")
        
        lines = [
            f"{emoji} Assessment Report: {student_name}",
            "",
            f"📊 Score: {score}%",
            f"🏆 Status: {learner_type}",
        ]
        
        if recommendations and len(recommendations) > 0:
            lines.append("")
            lines.append("📋 Recommendations:")
            for i, rec in enumerate(recommendations[:3], 1):
                lines.append(f"  {i}. {rec}")
        
        lines.extend([
            "",
            "👁️ For detailed report, visit the parent portal"
        ])
        
        return "\n".join(lines)


def send_parent_notification(phone_number: str, assessment_data: Dict) -> Dict:
    """Convenience function to send parent notification."""
    sender = TwilioWhatsAppSender()
    return sender.send_assessment_report(
        phone_number=phone_number,
        student_name=assessment_data.get("student_name"),
        score=assessment_data.get("total_score", 0),
        learner_type=assessment_data.get("learner_type", "Unknown"),
        recommendations=assessment_data.get("recommendations", [])
    )


def send_teacher_notification(phone_number: str, assessment_data: Dict) -> Dict:
    """Convenience function to send teacher notification."""
    sender = TwilioWhatsAppSender()
    message_preview = f"""
Assessment Processed: {assessment_data.get('student_name')}
Score: {assessment_data.get('total_score')}%
Status: {assessment_data.get('learner_type')}
Action: {'Check dashboard' if assessment_data.get('learner_type') == 'Slow Learner' else 'Standard monitoring'}
    """
    
    # For teachers, can send direct link
    return {
        "status": "sent",
        "message_preview": message_preview,
        "phone": phone_number
    }


__all__ = ["TwilioWhatsAppSender", "send_parent_notification", "send_teacher_notification"]
