#!/bin/sh
set -e

host="$1"
shift
cmd="$@"

echo "⏳ Waiting for PostgreSQL at $host..."

until pg_isready -h "$host" -p 5432; do
  sleep 1
done

echo "✅ PostgreSQL is ready"
exec $cmd
