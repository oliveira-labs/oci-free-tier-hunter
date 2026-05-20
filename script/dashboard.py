import time
import os
from datetime import datetime
import re
import sys

# Cores ANSI
BLUE = "\033[94m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BOLD = "\033[1m"
RESET = "\033[0m"

# Ativa suporte ANSI no Windows para evitar o piscar
if os.name == 'nt':
    os.system('')

def move_cursor_to_top():
    sys.stdout.write("\033[H")
    sys.stdout.flush()

def get_log_stats(file_path):
    if not os.path.exists(file_path):
        return None, 0, datetime.now(), datetime.now()
    
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            all_lines = [l.strip() for l in f.readlines() if l.strip()]
            date_lines = [l for l in all_lines if re.match(r'^\d{4}-\d{2}-\d{2}', l)]
            
            if not date_lines:
                return None, 0, datetime.now(), datetime.now()
            
            attempts = len(date_lines)
            first_line = date_lines[0]
            last_line = date_lines[-1]
            full_last_line = all_lines[-1]

            def parse_date(line):
                date_str = line.split(" - ")[0]
                return datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S,%f")

            start_time = parse_date(first_line)
            last_time = parse_date(last_line)
            
            return full_last_line, attempts, start_time, last_time
    except Exception:
        return None, 0, datetime.now(), datetime.now()

def monitor():
    log_file = "launch_instance.log"
    # Limpa a tela apenas uma vez ao iniciar
    os.system('cls' if os.name == 'nt' else 'clear')
    
    while True:
        move_cursor_to_top()
        last_status_line, total_attempts, start_time, last_time = get_log_stats(log_file)
        
        now = datetime.now()
        elapsed = (now - start_time)
        
        hours, remainder = divmod(int(elapsed.total_seconds()), 3600)
        minutes, seconds = divmod(remainder, 60)
        total_time_str = f"{hours}h {minutes:02d}m {seconds:02d}s"

        seconds_since_last = (now - last_time).total_seconds()
        countdown = max(0, int(63 - seconds_since_last))
        
        is_success = last_status_line and "200" in last_status_line
        status_msg = f"{GREEN}✅ MÁQUINA CRIADA!{RESET}" if is_success else f"{YELLOW}🕒 EM BUSCA... (Status 500){RESET}"

        print("="*65)
        print(f"       🚀 {BOLD}OLIVEIRA LABS{RESET} - PAINEL DE MONITORAMENTO 🚀")
        print("="*65)
        print(f"\n[DASHBOARD ATUALIZADO: {now.strftime('%H:%M:%S')}]")
        print("-" * 65)
        print(f"🔹 PROJETO:        Oliveira Labs")
        print(f"🔹 STATUS ATUAL:   {status_msg}")
        print(f"🔹 TENTATIVAS:     {total_attempts} vezes")
        print(f"🔹 TEMPO TOTAL:    {total_time_str} rodando")
        
        if not is_success:
            print(f"\n⏳ PRÓXIMA TENTATIVA EM: {countdown} segundos...")
            progress = min(1.0, (63 - countdown) / 63)
            bar_len = int(progress * 30)
            bar = "#" * bar_len
            spaces = "-" * (30 - bar_len)
            print(f"   [{BLUE}{bar}{RESET}{spaces}]")
        else:
            print(f"\n🎉 {GREEN}CONSEGUIMOS! Verifique o console da Oracle.{RESET}")

        print("\n" + "="*65)
        print("  Pressione CTRL+C para fechar este painel.")
        print("="*65)
        
        time.sleep(1)

if __name__ == "__main__":
    monitor()
