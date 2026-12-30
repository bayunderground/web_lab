#!/usr/bin/env bash
# PHASE 6 pre-flight resource check (ADR-007 / resource limits)
# Exit 0 if all limits OK, exit 1 otherwise.
# Thresholds (candidate caps):
#   MemAvailable >= 4 GB (4,000,000 kB)
#   Firefox summed RSS <= 1.5 GB (1,536,000 kB)
#   Disk free on / >= 15%

MIN_MEM_KB=4000000
MAX_RSS_KB=1536000
MIN_DISK_PCT=15

ok=true

mem_avail=$(awk '/MemAvailable/ {print $2}' /proc/meminfo)
rss=$(ps aux | awk '/firefox/ && !/USER/ {sum += $6} END {print sum+0}')
disk_free=$(df -P / | awk 'NR==2 {print $5}' | tr -d '%')

echo "MemAvailable: $mem_avail kB"
echo "Firefox summed RSS: $rss kB"
echo "Free disk / : $disk_free%"

if [ "$mem_avail" -lt "$MIN_MEM_KB" ]; then
  echo "FAIL: MemAvailable ${mem_avail}kB < ${MIN_MEM_KB}kB (4 GB)"
  ok=false
fi
if [ "$rss" -gt "$MAX_RSS_KB" ]; then
  echo "FAIL: Firefox RSS ${rss}kB > ${MAX_RSS_KB}kB (1.5 GB)"
  ok=false
fi
if [ "$disk_free" -lt "$MIN_DISK_PCT" ]; then
  echo "FAIL: Disk free ${disk_free}% < ${MIN_DISK_PCT}%"
  ok=false
fi

if $ok; then
  echo "PASS: within limits"
else
  echo "FAIL: one or more limits violated"
fi

if $ok; then exit 0; else exit 1; fi
