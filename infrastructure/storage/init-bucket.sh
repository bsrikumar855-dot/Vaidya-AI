#!/bin/sh
# Creates the artifact bucket if it does not exist. Safe to run repeatedly.
set -eu
weed_shell() { echo "$1" | weed shell -master=object-storage:9333 -filer=object-storage:8888; }
if weed_shell "s3.bucket.list" | grep -qE "^ *$S3_BUCKET[[:space:]]"; then
  echo "Bucket $S3_BUCKET already exists"
  exit 0
fi
weed_shell "s3.bucket.create -name $S3_BUCKET"
weed_shell "s3.bucket.list" | grep -qE "^ *$S3_BUCKET[[:space:]]"
echo "Bucket $S3_BUCKET created"
