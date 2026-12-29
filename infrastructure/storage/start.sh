#!/bin/sh
# Starts a single-node SeaweedFS with S3 credentials taken from the environment.
set -eu
umask 077
cat > /tmp/s3.json <<EOF
{"identities":[{"name":"vaidya","credentials":[{"accessKey":"$S3_ACCESS_KEY_ID","secretKey":"$S3_SECRET_ACCESS_KEY"}],"actions":["Read:$S3_BUCKET","Write:$S3_BUCKET","List:$S3_BUCKET"]}]}
EOF
umask 022
exec weed server -dir=/data -ip=object-storage -ip.bind=0.0.0.0 -master.volumeSizeLimitMB=1024 \
  -filer -s3 -s3.port=8333 -s3.config=/tmp/s3.json
