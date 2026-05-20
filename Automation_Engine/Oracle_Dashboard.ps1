# ==============================================================================
# ORACLE CLOUD ARM MONITOR - OLIVEIRA LABS
# ==============================================================================

$SSH_KEY = "C:/caminho/para/sua/chave_privada_da_vm.pem"
$REMOTE_USER = "ubuntu"
$REMOTE_IP = "SEU_IP_PUBLICO_AMD_AQUI"

function Show-Dashboard {
    param ($data)
    Clear-Host

    $currentDate = Get-Date -Format "dd/MM/yyyy HH:mm:ss"
    
    Write-Host "==========================================================" -ForegroundColor Cyan
    Write-Host "          ORACLE CLOUD - MONITOR DE BUSCA                " -ForegroundColor White -BackgroundColor DarkBlue
    Write-Host "==========================================================" -ForegroundColor Cyan
    Write-Host ""
    
    Write-Host "  Alvo: Oliveira Labs (ARM 24GB)" -ForegroundColor Yellow
    Write-Host "----------------------------------------------------------" -ForegroundColor Gray
    
    $statusText = "Buscando..."
    if ($data.success -eq $true) { $statusText = "CRIADA!" }
    elseif ($data.status) { $statusText = $data.status }

    Write-Host "  Status Atual:    " -NoNewline -ForegroundColor Gray
    Write-Host "[$statusText]" -ForegroundColor Cyan

    Write-Host "  Tentativas:      " -NoNewline -ForegroundColor Gray
    Write-Host "$($data.attempts)" -ForegroundColor White

    Write-Host "  Hora Brasilia:   " -NoNewline -ForegroundColor Gray
    Write-Host "$($data.horario_brasilia)" -ForegroundColor Green

    Write-Host "  Ultima Tentativa:" -NoNewline -ForegroundColor Gray
    Write-Host " [$($data.last_attempt)]" -ForegroundColor DarkGray

    Write-Host "----------------------------------------------------------" -ForegroundColor Gray
    Write-Host "  Atualizando a cada 60s... (Ctrl+C para sair)" -ForegroundColor DarkCyan
    Write-Host "  Log Windows: $currentDate" -ForegroundColor DarkGray
    Write-Host ""
}

Write-Host "Iniciando Dashboard... Aguarde conexao." -ForegroundColor Yellow

while ($true) {
    try {
        $jsonStr = ssh -i $SSH_KEY "$REMOTE_USER@$REMOTE_IP" "python3 /home/ubuntu/oracle-freetier/dashboard_stats.py"
        if ($jsonStr -and $jsonStr.Trim().StartsWith("{")) {
            $stats = $jsonStr | ConvertFrom-Json
            Show-Dashboard -data $stats
        }
    } catch {
        Write-Host "Erro de conexao. Tentando novamente..." -ForegroundColor Red
    }
    Start-Sleep -Seconds 60
}
