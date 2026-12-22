#!/usr/bin/env bash
set -euo pipefail

exec ssh -N -L 8080:127.0.0.1:8080 u_agent@orb