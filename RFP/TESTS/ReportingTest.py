
import unittest
import json
import smtplib
import datetime
import time
from unittest.mock import Mock, patch, MagicMock, call
from enum import Enum
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional
import logging
import threading
import queue


class Severity(Enum):
    """Problem severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class NotificationChannel(Enum):
    """Available notification channels"""
    EMAIL = "email"
    SLACK = "slack"
    SMS = "sms"
    WEBHOOK = "webhook"
    DATABASE = "database"
    FILE = "file"


@dataclass
class Problem:
    """Represents a detected problem"""
    id: str
    title: str
    description: str
    severity: Severity
    timestamp: datetime.datetime
    source: str
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class Report:
    """Represents a generated report"""
    id: str
    problems: List[Problem]
    generated_at: datetime.datetime
    summary: str
    total_problems: int
    severity_breakdown: Dict[str, int]
    
    def to_dict(self):
        return {
            'id': self.id,
            'problems': [asdict(p) for p in self.problems],
            'generated_at': self.generated_at.isoformat(),
            'summary': self.summary,
            'total_problems': self.total_problems,
            'severity_breakdown': self.severity_breakdown
        }


class ReportingModule:
    """Main reporting module that detects problems and sends reports"""
    
    def __init__(self, config=None):
        self.config = config or {}
        self.problems = []
        self.notification_handlers = {}
        self.report_history = []
        self.thresholds = self.config.get('thresholds', {
            Severity.CRITICAL: 1,  # Send immediately
            Severity.HIGH: 3,      # Send after 3 problems
            Severity.MEDIUM: 5,    # Send after 5 problems
            Severity.LOW: 10       # Send after 10 problems
        })
        self.batch_size = self.config.get('batch_size', 100)
        self.rate_limit = self.config.get('rate_limit', {
            'max_reports_per_hour': 10,
            'max_reports_per_day': 50
        })
        self.sent_reports_tracker = []
        self.logger = logging.getLogger(__name__)
        
        # Initialize notification handlers
        self._setup_notification_handlers()
    
    def _setup_notification_handlers(self):
        """Setup notification handlers based on configuration"""
        channels = self.config.get('notification_channels', [NotificationChannel.EMAIL])
        
        for channel in channels:
            if channel == NotificationChannel.EMAIL:
                self.notification_handlers[channel] = self._send_email_notification
            elif channel == NotificationChannel.SLACK:
                self.notification_handlers[channel] = self._send_slack_notification
            elif channel == NotificationChannel.SMS:
                self.notification_handlers[channel] = self._send_sms_notification
            elif channel == NotificationChannel.WEBHOOK:
                self.notification_handlers[channel] = self._send_webhook_notification
            elif channel == NotificationChannel.DATABASE:
                self.notification_handlers[channel] = self._save_to_database
            elif channel == NotificationChannel.FILE:
                self.notification_handlers[channel] = self._save_to_file
    
    def detect_problem(self, problem: Problem) -> bool:
        """Detect and register a problem"""
        try:
            self.problems.append(problem)
            self.logger.info(f"Problem detected: {problem.id} - {problem.title}")
            
            # Check if we should send a report
            should_send = self._should_send_report(problem)
            
            if should_send:
                report = self._generate_report()
                self._send_report(report)
                return True
            
            return False
        except Exception as e:
            self.logger.error(f"Error detecting problem: {str(e)}")
            raise
    
    def detect_multiple_problems(self, problems: List[Problem]) -> int:
        """Detect multiple problems at once"""
        reports_sent = 0
        
        for problem in problems:
            if self.detect_problem(problem):
                reports_sent += 1
        
        return reports_sent
    
    def _should_send_report(self, latest_problem: Problem) -> bool:
        """Determine if a report should be sent based on thresholds and conditions"""
        
        # Always send for critical problems
        if latest_problem.severity == Severity.CRITICAL:
            return True
        
        # Check rate limiting
        if not self._check_rate_limit():
            return False
        
        # Check severity thresholds
        severity_count = sum(1 for p in self.problems if p.severity == latest_problem.severity)
        threshold = self.thresholds.get(latest_problem.severity, float('inf'))
        
        if severity_count >= threshold:
            return True
        
        # Check batch size threshold
        if len(self.problems) >= self.batch_size:
            return True
        
        # Check time-based triggers (if configured)
        if self._check_time_based_triggers():
            return True
        
        return False
    
    def _check_rate_limit(self) -> bool:
        """Check if we're within rate limits"""
        now = datetime.datetime.now()
        hour_ago = now - datetime.timedelta(hours=1)
        day_ago = now - datetime.timedelta(days=1)
        
        # Count reports sent in the last hour and day
        recent_reports = [r for r in self.sent_reports_tracker if r > hour_ago]
        daily_reports = [r for r in self.sent_reports_tracker if r > day_ago]
        
        hourly_limit = self.rate_limit.get('max_reports_per_hour', float('inf'))
        daily_limit = self.rate_limit.get('max_reports_per_day', float('inf'))
        
        return len(recent_reports) < hourly_limit and len(daily_reports) < daily_limit
    
    def _check_time_based_triggers(self) -> bool:
        """Check if time-based triggers should fire a report"""
        schedule = self.config.get('schedule', {})
        
        if 'interval_minutes' in schedule:
            if not hasattr(self, '_last_scheduled_report'):
                self._last_scheduled_report = datetime.datetime.now()
                return False
            
            interval = datetime.timedelta(minutes=schedule['interval_minutes'])
            if datetime.datetime.now() - self._last_scheduled_report >= interval:
                self._last_scheduled_report = datetime.datetime.now()
                return True
        
        return False
    
    def _generate_report(self) -> Report:
        """Generate a report from current problems"""
        now = datetime.datetime.now()
        report_id = f"report_{now.strftime('%Y%m%d_%H%M%S')}_{id(self)}"
        
        # Calculate severity breakdown
        severity_breakdown = {}
        for severity in Severity:
            severity_breakdown[severity.value] = sum(
                1 for p in self.problems if p.severity == severity
            )
        
        # Generate summary
        total_problems = len(self.problems)
        critical_count = severity_breakdown.get(Severity.CRITICAL.value, 0)
        high_count = severity_breakdown.get(Severity.HIGH.value, 0)
        
        if critical_count > 0:
            summary = f"URGENT: {critical_count} critical issues detected"
        elif high_count > 0:
            summary = f"WARNING: {high_count} high priority issues detected"
        else:
            summary = f"INFO: {total_problems} issues detected"
        
        report = Report(
            id=report_id,
            problems=self.problems.copy(),
            generated_at=now,
            summary=summary,
            total_problems=total_problems,
            severity_breakdown=severity_breakdown
        )
        
        # Clear problems after generating report
        self.problems.clear()
        
        return report
    
    def _send_report(self, report: Report) -> bool:
        """Send report through all configured channels"""
        success_count = 0
        total_channels = len(self.notification_handlers)
        
        for channel, handler in self.notification_handlers.items():
            try:
                handler(report)
                success_count += 1
                self.logger.info(f"Report sent successfully via {channel.value}")
            except Exception as e:
                self.logger.error(f"Failed to send report via {channel.value}: {str(e)}")
        
        # Track sent report for rate limiting
        self.sent_reports_tracker.append(datetime.datetime.now())
        
        # Keep only recent timestamps for rate limiting
        cutoff = datetime.datetime.now() - datetime.timedelta(days=1)
        self.sent_reports_tracker = [t for t in self.sent_reports_tracker if t > cutoff]
        
        # Store report in history
        self.report_history.append(report)
        
        return success_count > 0
    
    def _send_email_notification(self, report: Report):
        """Send email notification"""
        email_config = self.config.get('email', {})
        
        # Mock SMTP sending for testing
        if hasattr(self, '_mock_smtp'):
            self._mock_smtp.send_report(report)
            return
        
        # Real implementation would use smtplib
        smtp_server = email_config.get('smtp_server', 'localhost')
        smtp_port = email_config.get('smtp_port', 587)
        username = email_config.get('username', '')
        password = email_config.get('password', '')
        recipients = email_config.get('recipients', [])
        
        subject = f"Problem Report: {report.summary}"
        body = self._format_email_body(report)
        
        # Simulate sending email
        self.logger.info(f"Sending email to {recipients}: {subject}")
    
    def _send_slack_notification(self, report: Report):
        """Send Slack notification"""
        slack_config = self.config.get('slack', {})
        webhook_url = slack_config.get('webhook_url', '')
        
        message = self._format_slack_message(report)
        
        # Mock Slack API call
        if hasattr(self, '_mock_slack'):
            self._mock_slack.send_message(message)
            return
        
        self.logger.info(f"Sending Slack message: {message[:100]}...")
    
    def _send_sms_notification(self, report: Report):
        """Send SMS notification"""
        sms_config = self.config.get('sms', {})
        phone_numbers = sms_config.get('phone_numbers', [])
        
        message = self._format_sms_message(report)
        
        # Mock SMS sending
        if hasattr(self, '_mock_sms'):
            self._mock_sms.send_message(phone_numbers, message)
            return
        
        self.logger.info(f"Sending SMS to {phone_numbers}: {message}")
    
    def _send_webhook_notification(self, report: Report):
        """Send webhook notification"""
        webhook_config = self.config.get('webhook', {})
        url = webhook_config.get('url', '')
        
        payload = report.to_dict()
        
        # Mock webhook call
        if hasattr(self, '_mock_webhook'):
            self._mock_webhook.post(url, payload)
            return
        
        self.logger.info(f"Sending webhook to {url}")
    
    def _save_to_database(self, report: Report):
        """Save report to database"""
        db_config = self.config.get('database', {})
        
        # Mock database save
        if hasattr(self, '_mock_db'):
            self._mock_db.save_report(report)
            return
        
        self.logger.info(f"Saving report {report.id} to database")
    
    def _save_to_file(self, report: Report):
        """Save report to file"""
        file_config = self.config.get('file', {})
        file_path = file_config.get('path', f'/tmp/reports/{report.id}.json')
        
        # Mock file save
        if hasattr(self, '_mock_file'):
            self._mock_file.save_report(report, file_path)
            return
        
        self.logger.info(f"Saving report to {file_path}")
    
    def _format_email_body(self, report: Report) -> str:
        """Format email body"""
        body = f"""
Problem Report Generated: {report.generated_at}
Report ID: {report.id}
Total Problems: {report.total_problems}

Summary: {report.summary}

Severity Breakdown:
- Critical: {report.severity_breakdown.get('critical', 0)}
- High: {report.severity_breakdown.get('high', 0)}
- Medium: {report.severity_breakdown.get('medium', 0)}
- Low: {report.severity_breakdown.get('low', 0)}

Problem Details:
"""
        for problem in report.problems:
            body += f"\n- [{problem.severity.value.upper()}] {problem.title}: {problem.description}"
        
        return body
    
    def _format_slack_message(self, report: Report) -> str:
        """Format Slack message"""
        emoji = "🚨" if any(p.severity == Severity.CRITICAL for p in report.problems) else "⚠️"
        return f"{emoji} {report.summary} - {report.total_problems} issues detected"
    
    def _format_sms_message(self, report: Report) -> str:
        """Format SMS message"""
        return f"ALERT: {report.summary}. Check your email for details."
    
    def force_send_report(self) -> Optional[Report]:
        """Force sending a report with current problems"""
        if not self.problems:
            return None
        
        report = self._generate_report()
        self._send_report(report)
        return report
    
    def get_report_history(self) -> List[Report]:
        """Get history of sent reports"""
        return self.report_history.copy()
    
    def clear_problems(self):
        """Clear current problems without sending report"""
        self.problems.clear()
    
    def get_current_problems(self) -> List[Problem]:
        """Get current detected problems"""
        return self.problems.copy()


class TestReportingModule(unittest.TestCase):
    """Test suite for the reporting module"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = {
            'notification_channels': [NotificationChannel.EMAIL, NotificationChannel.SLACK],
            'thresholds': {
                Severity.CRITICAL: 1,
                Severity.HIGH: 2,
                Severity.MEDIUM: 3,
                Severity.LOW: 5
            },
            'batch_size': 10,
            'rate_limit': {
                'max_reports_per_hour': 5,
                'max_reports_per_day': 20
            },
            'email': {
                'recipients': ['admin@example.com', 'ops@example.com']
            },
            'slack': {
                'webhook_url': 'https://hooks.slack.com/test'
            }
        }
        
        self.reporting_module = ReportingModule(self.config)
        
        # Set up mocks
        self.reporting_module._mock_smtp = Mock()
        self.reporting_module._mock_slack = Mock()
        self.reporting_module._mock_sms = Mock()
        self.reporting_module._mock_webhook = Mock()
        self.reporting_module._mock_db = Mock()
        self.reporting_module._mock_file = Mock()
    
    def _create_test_problem(self, severity=Severity.MEDIUM, title="Test Problem"):
        """Helper to create test problems"""
        return Problem(
            id=f"problem_{int(time.time())}_{id(self)}",
            title=title,
            description=f"Test problem description for {title}",
            severity=severity,
            timestamp=datetime.datetime.now(),
            source="test_system",
            metadata={"test": True}
        )
    
    def test_critical_problem_sends_immediate_report(self):
        """Test that critical problems trigger immediate reports"""
        problem = self._create_test_problem(Severity.CRITICAL, "Critical Database Failure")
        
        result = self.reporting_module.detect_problem(problem)
        
        self.assertTrue(result, "Critical problem should trigger immediate report")
        self.assertEqual(len(self.reporting_module.report_history), 1)
        
        # Verify notifications were sent
        self.reporting_module._mock_smtp.send_report.assert_called_once()
        self.reporting_module._mock_slack.send_message.assert_called_once()
    
    def test_high_severity_threshold_triggers_report(self):
        """Test that high severity problems trigger reports at threshold"""
        # First high problem should not trigger report
        problem1 = self._create_test_problem(Severity.HIGH, "High Problem 1")
        result1 = self.reporting_module.detect_problem(problem1)
        self.assertFalse(result1)
        
        # Second high problem should trigger report (threshold is 2)
        problem2 = self._create_test_problem(Severity.HIGH, "High Problem 2")
        result2 = self.reporting_module.detect_problem(problem2)
        self.assertTrue(result2)
        
        self.assertEqual(len(self.reporting_module.report_history), 1)
    
    def test_medium_severity_threshold_triggers_report(self):
        """Test medium severity threshold behavior"""
        # Add 2 medium problems (threshold is 3)
        for i in range(2):
            problem = self._create_test_problem(Severity.MEDIUM, f"Medium Problem {i+1}")
            result = self.reporting_module.detect_problem(problem)
            self.assertFalse(result, f"Medium problem {i+1} should not trigger report yet")
        
        # Third medium problem should trigger report
        problem3 = self._create_test_problem(Severity.MEDIUM, "Medium Problem 3")
        result3 = self.reporting_module.detect_problem(problem3)
        self.assertTrue(result3, "Third medium problem should trigger report")
        
        self.assertEqual(len(self.reporting_module.report_history), 1)
    
    def test_low_severity_threshold_triggers_report(self):
        """Test low severity threshold behavior"""
        # Add 4 low problems (threshold is 5)
        for i in range(4):
            problem = self._create_test_problem(Severity.LOW, f"Low Problem {i+1}")
            result = self.reporting_module.detect_problem(problem)
            self.assertFalse(result)
        
        # Fifth low problem should trigger report
        problem5 = self._create_test_problem(Severity.LOW, "Low Problem 5")
        result5 = self.reporting_module.detect_problem(problem5)
        self.assertTrue(result5)
        
        self.assertEqual(len(self.reporting_module.report_history), 1)
    
    def test_batch_size_threshold_triggers_report(self):
        """Test that batch size threshold triggers reports"""
        # Configure smaller batch size for testing
        self.reporting_module.batch_size = 3
        
        # Add 2 low problems (below all thresholds)
        for i in range(2):
            problem = self._create_test_problem(Severity.LOW, f"Batch Problem {i+1}")
            result = self.reporting_module.detect_problem(problem)
            self.assertFalse(result)
        
        # Third problem should trigger due to batch size
        problem3 = self._create_test_problem(Severity.LOW, "Batch Problem 3")
        result3 = self.reporting_module.detect_problem(problem3)
        self.assertTrue(result3, "Batch size threshold should trigger report")
    
    def test_multiple_problems_detection(self):
        """Test detecting multiple problems at once"""
        problems = [
            self._create_test_problem(Severity.MEDIUM, "Problem 1"),
            self._create_test_problem(Severity.MEDIUM, "Problem 2"),
            self._create_test_problem(Severity.CRITICAL, "Critical Problem")
        ]
        
        reports_sent = self.reporting_module.detect_multiple_problems(problems)
        
        # Should send 2 reports: one for first 2 medium problems, one for critical
        self.assertGreaterEqual(reports_sent, 1)
        self.assertGreater(len(self.reporting_module.report_history), 0)
    
    def test_rate_limiting_prevents_excessive_reports(self):
        """Test that rate limiting prevents too many reports"""
        # Configure aggressive rate limiting
        self.reporting_module.rate_limit = {
            'max_reports_per_hour': 1,
            'max_reports_per_day': 2
        }
        
        # Send first critical problem (should succeed)
        problem1 = self._create_test_problem(Severity.CRITICAL, "Critical 1")
        result1 = self.reporting_module.detect_problem(problem1)
        self.assertTrue(result1)
        
        # Send second critical problem (should be rate limited)
        problem2 = self._create_test_problem(Severity.CRITICAL, "Critical 2")
        result2 = self.reporting_module.detect_problem(problem2)
        self.assertFalse(result2, "Second report should be rate limited")
    
    def test_force_send_report(self):
        """Test forcing a report to be sent"""
        # Add some problems without triggering thresholds
        problem = self._create_test_problem(Severity.LOW, "Forced Report Problem")
        self.reporting_module.detect_problem(problem)
        
        # Force send report
        report = self.reporting_module.force_send_report()
        
        self.assertIsNotNone(report)
        self.assertEqual(len(self.reporting_module.report_history), 1)
        self.assertEqual(len(report.problems), 1)
    
    def test_force_send_report_with_no_problems(self):
        """Test forcing a report when no problems exist"""
        report = self.reporting_module.force_send_report()
        self.assertIsNone(report)
    
    def test_report_content_accuracy(self):
        """Test that generated reports contain accurate information"""
        problems = [
            self._create_test_problem(Severity.CRITICAL, "Critical Issue"),
            self._create_test_problem(Severity.HIGH, "High Issue"),
            self._create_test_problem(Severity.MEDIUM, "Medium Issue")
        ]
        
        for problem in problems:
            self.reporting_module.problems.append(problem)
        
        report = self.reporting_module._generate_report()
        
        self.assertEqual(report.total_problems, 3)
        self.assertEqual(len(report.problems), 3)
        self.assertEqual(report.severity_breakdown['critical'], 1)
        self.assertEqual(report.severity_breakdown['high'], 1)
        self.assertEqual(report.severity_breakdown['medium'], 1)
        self.assertIn("URGENT", report.summary)  # Should be urgent due to critical issue
    
    def test_email_notification_formatting(self):
        """Test email notification formatting"""
        problem = self._create_test_problem(Severity.HIGH, "Email Test Problem")
        self.reporting_module.problems.append(problem)
        
        report = self.reporting_module._generate_report()
        email_body = self.reporting_module._format_email_body(report)
        
        self.assertIn("Email Test Problem", email_body)
        self.assertIn("HIGH", email_body)
        self.assertIn("Total Problems: 1", email_body)
    
    def test_slack_message_formatting(self):
        """Test Slack message formatting"""
        problem = self._create_test_problem(Severity.CRITICAL, "Slack Test")
        self.reporting_module.problems.append(problem)
        
        report = self.reporting_module._generate_report()
        slack_message = self.reporting_module._format_slack_message(report)
        
        self.assertIn("🚨", slack_message)  # Critical emoji
        self.assertIn("1 issues detected", slack_message)
    
    def test_sms_message_formatting(self):
        """Test SMS message formatting"""
        problem = self._create_test_problem(Severity.HIGH, "SMS Test")
        self.reporting_module.problems.append(problem)
        
        report = self.reporting_module._generate_report()
        sms_message = self.reporting_module._format_sms_message(report)
        
        self.assertIn("ALERT", sms_message)
        self.assertIn("Check your email", sms_message)
    
    def test_notification_channel_failure_handling(self):
        """Test handling of notification channel failures"""
        # Mock one channel to fail
        self.reporting_module._mock_smtp.send_report.side_effect = Exception("SMTP Error")
        
        problem = self._create_test_problem(Severity.CRITICAL, "Failure Test")
        result = self.reporting_module.detect_problem(problem)
        
        # Should still return True if at least one channel succeeded
        self.assertTrue(result)
        
        # Slack should still be called despite SMTP failure
        self.reporting_module._mock_slack.send_message.assert_called_once()
    
    def test_all_notification_channels_failure(self):
        """Test behavior when all notification channels fail"""
        # Mock all channels to fail
        self.reporting_module._mock_smtp.send_report.side_effect = Exception("SMTP Error")
        self.reporting_module._mock_slack.send_message.side_effect = Exception("Slack Error")
        
        problem = self._create_test_problem(Severity.CRITICAL, "All Failure Test")
        
        # Should still track the report even if sending fails
        with self.assertLogs(level='ERROR'):
            result = self.reporting_module.detect_problem(problem)
        
        # Report should still be in history even if sending failed
        self.assertEqual(len(self.reporting_module.report_history), 1)
    
    def test_clear_problems_functionality(self):
        """Test clearing problems without sending report"""
        problem = self._create_test_problem(Severity.MEDIUM, "Clear Test")
        self.reporting_module.detect_problem(problem)
        
        self.assertEqual(len(self.reporting_module.get_current_problems()), 0)  # Should be cleared after detection
        
        # Add another problem and clear manually
        problem2 = self._create_test_problem(Severity.LOW, "Manual Clear Test")
        self.reporting_module.problems.append(problem2)
        
        self.assertEqual(len(self.reporting_module.get_current_problems()), 1)
        
        self.reporting_module.clear_problems()
        self.assertEqual(len(self.reporting_module.get_current_problems()), 0)
    
    def test_report_history_tracking(self):
        """Test that report history is properly tracked"""
        initial_history_count = len(self.reporting_module.get_report_history())
        
        # Send multiple reports
        for i in range(3):
            problem = self._create_test_problem(Severity.CRITICAL, f"History Test {i}")
            self.reporting_module.detect_problem(problem)
        
        history = self.reporting_module.get_report_history()
        self.assertEqual(len(history), initial_history_count + 3)
        
        # Verify history contains proper report objects
        for report in history[-3:]:  # Last 3 reports
            self.assertIsInstance(report, Report)
            self.assertIsInstance(report.generated_at, datetime.datetime)


class TestReportingModuleConfiguration(unittest.TestCase):
    """Test configuration-related functionality"""
    
    def test_default_configuration(self):
        """Test module with default configuration"""
        module = ReportingModule()
        
        # Should have default thresholds
        self.assertIn(Severity.CRITICAL, module.thresholds)
        self.assertEqual(module.thresholds[Severity.CRITICAL], 1)
    
    def test_custom_thresholds(self):
        """Test custom threshold configuration"""
        config = {
            'thresholds': {
                Severity.CRITICAL: 2,  # Custom threshold
                Severity.HIGH: 1,
                Severity.MEDIUM: 1,
                Severity.LOW: 1
            }
        }
        
        module = ReportingModule(config)
        
        # Critical problem should not trigger immediate report with threshold 2
        problem = Problem(
            id="test_custom_threshold",
            title="Custom Threshold Test",
            description="Testing custom thresholds",
            severity=Severity.CRITICAL,
            timestamp=datetime.datetime.now(),
            source="test"
        )
        
        result = module.detect_problem(problem)
        self.assertFalse(result, "First critical problem should not trigger with threshold 2")
    
    def test_time_based_triggers(self):
        """Test time-based report triggers"""
        config = {
            'schedule': {
                'interval_minutes': 1  # Very short interval for testing
            },
            'thresholds': {
                Severity.LOW: 100  # High threshold to prevent other triggers
            }
        }
        
        module = ReportingModule(config)
        
        # Add a problem that won't trigger threshold
        problem = Problem(
            id="time_test",
            title="Time Test",
            description="Testing time triggers",
            severity=Severity.LOW,
            timestamp=datetime.datetime.now(),
            source="test"
        )
        
        # Mock time passage
        module._last_scheduled_report = datetime.datetime.now() - datetime.timedelta(minutes=2)
        
        result = module.detect_problem(problem)
        self.assertTrue(result, "Time-based trigger should fire report")


class TestReportingModuleIntegration(unittest.TestCase):
    """Integration tests for the reporting module"""
    
    def setUp(self):
        self.config = {
            'notification_channels': [NotificationChannel.EMAIL, NotificationChannel.DATABASE],
            'thresholds': {
                Severity.CRITICAL: 1,
                Severity.HIGH: 2
            }
        }
        self.module = ReportingModule(self.config)
        self.module._mock_smtp = Mock()
        self.module._mock_db = Mock()
    
    def test_end_to_end_critical_problem_flow(self):
        """Test complete flow for critical problem detection and reporting"""
        problem = Problem(
            id="integration_critical",
            title="Database Connection Lost",
            description="Unable to connect to primary database",
            severity=Severity.CRITICAL,
            timestamp=datetime.datetime.now(),
            source="database_monitor",
            metadata={"host": "db