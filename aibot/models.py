"""
AI Bot Models
Tracks AI parse attempts for auditing and debugging.
All tables include created_at and updated_at.
"""

from django.db import models
from django.conf import settings


class AIParseLog(models.Model):
    """
    Logs every AI parse attempt — input text, output JSON, confidence, and whether it succeeded.
    Used for debugging and evaluating prompt quality.
    """

    TYPE_NATURAL = 'natural'
    TYPE_BILL = 'bill'
    PARSE_TYPES = [(TYPE_NATURAL, 'Natural language'), (TYPE_BILL, 'Bill text')]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    parse_type = models.CharField(max_length=16, choices=PARSE_TYPES)
    input_text = models.TextField()
    # Raw JSON string returned by the model
    raw_response = models.TextField(blank=True)
    # Parsed and validated result (may differ from raw if post-processed)
    parsed_result = models.JSONField(null=True, blank=True)
    success = models.BooleanField(default=False)
    error_message = models.TextField(blank=True)
    # Latency in milliseconds
    latency_ms = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ai_parse_logs'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.parse_type} parse by {self.user} — {"OK" if self.success else "FAIL"}'