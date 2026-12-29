#!/bin/sh
# Creates the artifact bucket if it does not exist and waits until it accepts writes. Safe to run repeatedly.
set -eu
weed_shell() { echo "$1" | weed shell -master=object-storage:9333 -filer=object-storage:8888; }
has_bucket() { weed_shell "s3.bucket.list" | grep -qE "^ *$S3_BUCKET[[:space:]]"; }

if has_bucket; then
  echo "Bucket $S3_BUCKET already exists"
else
  weed_shell "s3.bucket.create -name $S3_BUCKET"
  has_bucket
  echo "Bucket $S3_BUCKET created"
fi

# SeaweedFS allocates volumes on the first write, which can hang for longer than a client timeout.
# Asking for a file id here triggers the allocation before the backend starts.
tries=0
until wget -q -T 5 -O /dev/null "http://object-storage:9333/dir/assign?collection=$S3_BUCKET" 2>/dev/null; do
  tries=$((tries + 1))
  if [ "$tries" -ge 60 ]; then
    echo "Bucket $S3_BUCKET does not accept writes" >&2
    exit 1
  fi
  sleep 1
done
echo "Bucket $S3_BUCKET is writable"
