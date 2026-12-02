#!/bin/bash
# Script para capturar logs do journalctl em tempo real em docs/resultado-journalctl.log

LOG_FILE="docs/resultado-journalctl.log"
PID_FILE="/tmp/atualizar-repositorio-journalctl.pid"

case "$1" in
  start)
    sudo journalctl -u atualizar-repositorio-bot.service -f > "$LOG_FILE" &
    echo $! > "$PID_FILE"
    echo "journalctl iniciado (PID $(cat $PID_FILE)). Logs em $LOG_FILE"
    ;;
  stop)
    if [ -f "$PID_FILE" ]; then
      kill $(cat "$PID_FILE")
      rm -f "$PID_FILE"
      echo "journalctl interrompido. Logs salvos em $LOG_FILE"
    else
      echo "journalctl não está em execução."
    fi
    ;;
  *)
    echo "Uso: $0 start|stop"
    exit 1
    ;;
esac
