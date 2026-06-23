from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from alerts.models import Alert, Camera


class DashboardSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = timezone.now().date()
        total_alerts_today = Alert.objects.filter(timestamp__date=today).count()
        pending_review_count = Alert.objects.filter(status='Under Review').count()
        false_alarm_count = Alert.objects.filter(evaluation_tag='False Alarm').count()
        false_alarm_rate_percent = (
            (false_alarm_count / total_alerts_today) * 100
            if total_alerts_today > 0
            else 0.0
        )
        active_camera_feeds = Camera.objects.filter(is_active=True).count()

        return Response(
            {
                'total_alerts_today': total_alerts_today,
                'pending_review_count': pending_review_count,
                'false_alarm_rate_percent': round(false_alarm_rate_percent, 1),
                'active_camera_feeds': active_camera_feeds,
            }
        )
