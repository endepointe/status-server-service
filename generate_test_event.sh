curl -X POST http://alerts.localhost/alert \
  -H "Content-Type: application/json" \
  -H "X-Alert-Token: $1" \
  -d '{
    "service": "nginx.service",
    "status": "failed",
    "host": "test-host",
    "details": "This is a test event"
  }'

for i in {1..5}; do
  curl -s -X POST http://alerts.localhost/alert \
    -H "Content-Type: application/json" \
    -H "X-Alert-Token: $1" \
    -d "{\"service\":\"nginx.service\",\"status\":\"failed\",\"host\":\"test-host\",\"details\":\"event #$i\"}";
  echo
done

