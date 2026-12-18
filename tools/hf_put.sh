#!/usr/bin/env bash
# Usage: hf_put.sh <local_file> '<presigned upload_url from media_upload>'
# PUTs a file to Higgsfield storage (then call media_confirm with the media_id).
set -euo pipefail
f="$1"; url="$2"
ct=$(python3 -c "import mimetypes,sys;print(mimetypes.guess_type(sys.argv[1])[0] or 'application/octet-stream')" "$f")
code=$(curl -sS -o /dev/null -w "%{http_code}" -X PUT -H "Content-Type: $ct" -H "If-None-Match: *" --data-binary @"$f" "$url")
echo "PUT $f -> HTTP $code"
[ "$code" = "200" ]
