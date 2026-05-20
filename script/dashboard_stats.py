import os
import re
import json
from datetime import datetime, timedelta

def get_stats():
    log_file = "launch_instance.log"
    stats = {
        "success": False,
        "attempts": 0,
        "horario_brasilia": "",
        "last_attempt": "Nenhuma tentativa registrada ainda.",
        "status": "Iniciando..."
    }
    
    # Hora de Brasília (UTC-3)
    utc_now = datetime.utcnow()
    brasilia_now = utc_now - timedelta(hours=3)
    stats["horario_brasilia"] = brasilia_now.strftime("%d/%m/%Y %H:%M:%S")
    
    if not os.path.exists(log_file):
        stats["status"] = "Aguardando logs de execução..."
        return stats
        
    try:
        with open(log_file, "r", encoding="utf-8") as f:
            all_lines = [l.strip() for l in f.readlines() if l.strip()]
            date_lines = [l for l in all_lines if re.match(r'^\d{4}-\d{2}-\d{2}', l)]
            
            if not date_lines:
                stats["status"] = "Buscando..."
                return stats
                
            stats["attempts"] = len(date_lines)
            last_line = date_lines[-1]
            stats["last_attempt"] = last_line
            
            is_success = any("200" in line for line in date_lines[-10:]) or os.path.exists("INSTANCE_CREATED")
            if is_success:
                stats["success"] = True
                stats["status"] = "CRIADA!"
            else:
                stats["status"] = "Buscando..."
    except Exception as e:
        stats["status"] = f"Erro ao ler logs: {str(e)}"
        
    return stats

if __name__ == "__main__":
    print(json.dumps(get_stats(), ensure_ascii=False))
