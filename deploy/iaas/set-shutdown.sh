#!/usr/bin/env bash
# Bu projenin Denmark East VM'si için otomatik kapanma desteklenmiyor.
set -euo pipefail
echo 'Denmark East schedules hizmetini desteklemiyor; başka bölge de InvalidScheduleLocation ile reddedildi.' >&2
echo 'Test sonunda: az vm deallocate -g rg-bulut-market-iaas -n vm-bulut-market' >&2
exit 1
