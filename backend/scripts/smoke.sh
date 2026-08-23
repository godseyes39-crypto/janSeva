#!/usr/bin/env bash
set -euo pipefail
API=http://localhost:8000/api/v1
j() { python3 -c "import sys,json;print(json.load(sys.stdin)['$1'])"; }

CIT=$(curl -s -X POST $API/auth/login -H 'content-type: application/json' \
  -d '{"identifier":"9333333333","password":"Password@123"}')
CTOK=$(echo "$CIT" | j access_token)

GR=$(curl -s -X POST $API/grievances -H "authorization: Bearer $CTOK" -H 'content-type: application/json' \
  -d '{"text":"Sewage drain is overflowing on FC Road and mosquitoes everywhere, children are getting sick","address_text":"FC Road, Shivajinagar, Pune","latitude":18.5290,"longitude":73.8410}')
GID=$(echo "$GR" | j id)
echo "created: $(echo "$GR" | j grievance_number)"
sleep 3
curl -s $API/grievances/$GID -H "authorization: Bearer $CTOK" | \
  python3 -c "import sys,json;d=json.load(sys.stdin);print('status',d['status'],'|',d['category']['code'] if d.get('category') else None,'|',d['priority'],'|',d['department']['name'] if d.get('department') else None,'|',d['ward']['code'] if d.get('ward') else None);print('reason:',d['ai_routing_reason']);print('deadline:',d['deadline'])"

curl -s $API/grievances/$GID/timeline -H "authorization: Bearer $CTOK" | python3 -c "import sys,json;[print(' -',h['new_status'],h['remarks']) for h in json.load(sys.stdin)]"

OFF=$(curl -s -X POST $API/auth/login -H 'content-type: application/json' -d '{"identifier":"9000000001","password":"Password@123"}' | j access_token)
curl -s "$API/officer/grievances" -H "authorization: Bearer $OFF" | python3 -c "import sys,json;d=json.load(sys.stdin);print('officer queue:',len(d))"

ADM=$(curl -s -X POST $API/auth/login -H 'content-type: application/json' -d '{"identifier":"9222222222","password":"Password@123"}' | j access_token)
curl -s "$API/analytics/overview" -H "authorization: Bearer $ADM" | python3 -c "import sys,json;d=json.load(sys.stdin);print('analytics:',{k:d[k] for k in ('total','pending','resolved','critical','overdue','duplicates')})"
curl -s "$API/analytics/hotspots" -H "authorization: Bearer $ADM" | python3 -c "import sys,json;d=json.load(sys.stdin);print('hotspots:',len(d))"
curl -s "$API/notifications" -H "authorization: Bearer $CTOK" | python3 -c "import sys,json;d=json.load(sys.stdin);print('notifications:',len(d))"
echo OK
