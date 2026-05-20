import oci
import base64
import configparser
import tarfile
import io
import subprocess
from pathlib import Path

# Configurações de Caminhos Relativos
BASE_DIR = Path(__file__).parent.parent
SCRIPT_DIR = BASE_DIR / "script"
OCI_CONFIG_PATH = SCRIPT_DIR / "oci_config"
OCI_ENV_PATH = SCRIPT_DIR / "oci.env"
MAIN_PY_PATH = SCRIPT_DIR / "main.py"
REQUIREMENTS_PATH = SCRIPT_DIR / "requirements.txt"
DASHBOARD_STATS_PATH = SCRIPT_DIR / "dashboard_stats.py"

def get_config_value(file_path, section, key):
    config = configparser.ConfigParser()
    config.read(file_path)
    return config.get(section, key)

def read_file(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()

def run_orchestrator():
    import sys
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    
    print("--- Oliveira Labs - Iniciando Orquestrador de Automacao ---")
    
    # 1. Carregar Configurações Locais
    if not OCI_CONFIG_PATH.exists():
        print(f"Erro: Arquivo de configuracao nao encontrado em {OCI_CONFIG_PATH}")
        return

    config = oci.config.from_file(str(OCI_CONFIG_PATH))
    identity = oci.identity.IdentityClient(config)
    compute = oci.core.ComputeClient(config)
    network = oci.core.VirtualNetworkClient(config)

    # Ler a chave privada
    key_path = Path(config['key_file'])
    if not key_path.exists():
        print(f"Erro: Chave privada nao encontrada em {key_path}")
        return
    key_content = read_file(key_path)

    main_py_content = read_file(MAIN_PY_PATH)
    env_content = read_file(OCI_ENV_PATH)
    req_content = read_file(REQUIREMENTS_PATH)
    
    # Criar um arquivo tar.gz em memória com todos os arquivos
    print("[1/4] Compactando arquivos para transferencia...")
    tar_buffer = io.BytesIO()
    with tarfile.open(fileobj=tar_buffer, mode="w:gz") as tar:
        # Adicionar main.py
        main_info = tarfile.TarInfo(name="main.py")
        main_info.size = len(main_py_content.encode('utf-8'))
        tar.addfile(main_info, io.BytesIO(main_py_content.encode('utf-8')))
        
        # Adicionar dashboard_stats.py se existir
        if DASHBOARD_STATS_PATH.exists():
            ds_content = read_file(DASHBOARD_STATS_PATH)
            ds_info = tarfile.TarInfo(name="dashboard_stats.py")
            ds_info.size = len(ds_content.encode('utf-8'))
            tar.addfile(ds_info, io.BytesIO(ds_content.encode('utf-8')))

        
        # Adicionar oci.env
        env_info = tarfile.TarInfo(name="oci.env")
        env_info.size = len(env_content.encode('utf-8'))
        tar.addfile(env_info, io.BytesIO(env_content.encode('utf-8')))
        
        # Adicionar requirements.txt
        req_info = tarfile.TarInfo(name="requirements.txt")
        req_info.size = len(req_content.encode('utf-8'))
        tar.addfile(req_info, io.BytesIO(req_content.encode('utf-8')))
        
        # Adicionar Versao ajustada do oci_config
        remote_base = "/home/ubuntu/oracle-freetier"
        remote_oci_config = f"""[DEFAULT]
user={config['user']}
fingerprint={config['fingerprint']}
tenancy={config['tenancy']}
region={config['region']}
key_file={remote_base}/key.pem
"""
        config_info = tarfile.TarInfo(name="oci_config")
        config_info.size = len(remote_oci_config.encode('utf-8'))
        tar.addfile(config_info, io.BytesIO(remote_oci_config.encode('utf-8')))
        
        # Adicionar Chave PEM
        key_info = tarfile.TarInfo(name="key.pem")
        key_info.size = len(key_content.encode('utf-8'))
        tar.addfile(key_info, io.BytesIO(key_content.encode('utf-8')))

    tar_buffer.seek(0)
    encoded_bundle = base64.b64encode(tar_buffer.read()).decode('utf-8')

    # 3. Gerar Script Cloud-Init (Bash)
    cloud_init_script = f"""#!/bin/bash
# Automacao Oliveira Labs - Setup via Bundle Compactado
apt-get update -y
apt-get install -y python3-pip python3-venv git

mkdir -p {remote_base}
cd {remote_base}

# Decodificar e Extrair o Pacote
echo "{encoded_bundle}" | base64 -d > bundle.tar.gz
tar -xzf bundle.tar.gz
rm bundle.tar.gz

# Ajustar caminhos e permissoes
sed -i 's|OCI_CONFIG=.*|OCI_CONFIG={remote_base}/oci_config|' oci.env
chmod 600 key.pem

# Setup Ambiente Python
python3 -m venv .venv
./.venv/bin/pip install --upgrade pip
./.venv/bin/pip install -r requirements.txt

# Iniciar Busca em Background
nohup ./.venv/bin/python3 main.py > search.log 2>&1 &
echo "Finalizado setup e iniciado script de busca."
"""

    encoded_user_data = base64.b64encode(cloud_init_script.encode('utf-8')).decode('utf-8')

    # Obter Compartment ID (Tenancy)
    root_compartment = config['tenancy']
    
    # 1. Tentar encontrar a Subnet em qualquer compartimento
    print("[2/4] Localizando Subnet...")
    env_vars = {}
    with open(OCI_ENV_PATH, 'r') as f:
        for line in f:
            if '=' in line and not line.startswith('#'):
                parts = line.strip().split('=', 1)
                if len(parts) == 2:
                    k, v = parts
                    env_vars[k] = v.strip('"\'')
    
    target_subnet_id = env_vars.get('OCI_SUBNET_ID')
    if not target_subnet_id:
        print("Erro: OCI_SUBNET_ID nao encontrado no oci.env")
        return

    # 2. Imagem Ubuntu 22.04 para AMD
    image_id = env_vars.get('OCI_IMAGE_ID')
    if not image_id:
        print("[3/4] Escolhendo Image ID...")
        try:
            images = compute.list_images(root_compartment, shape="VM.Standard.E2.1.Micro").data
            # Tentar Ubuntu 22.04 primeiro
            image_id = next((img.id for img in images if "Ubuntu" in img.operating_system and "22.04" in img.operating_system_version), None)
            # Se nao achar, pegar qualquer Ubuntu
            if not image_id:
                image_id = next((img.id for img in images if "Ubuntu" in img.operating_system), None)
            # Se ainda nao achar, pegar qualquer uma disponivel
            if not image_id:
                image_id = images[0].id
        except Exception as e:
            print(f"Erro ao buscar imagem: {e}")
            return

    # 3. Disponibilidade (ADs que suportam o shape Micro)
    print("[3/4] Detectando Dominio de Disponibilidade (AD) compativel...")
    ads = identity.list_availability_domains(root_compartment).data
    target_ad_names = []
    
    for ad in ads:
        shapes = [s.shape for s in compute.list_shapes(root_compartment, availability_domain=ad.name).data if "Micro" in s.shape]
        if shapes:
            target_ad_names.append(ad.name)
            
    if not target_ad_names:
        print("Erro: Nenhum AD com suporte a VM.Standard.E2.1.Micro foi encontrado.")
        return

    # Gerar Chave Publica a partir da Privada (Garante coincidencia perfeita)
    print("[4/4] Gerando chave publica a partir da privada...")
    try:
        result = subprocess.run(['ssh-keygen', '-y', '-f', str(key_path)], capture_output=True, text=True, check=True)
        ssh_public_key = result.stdout.strip()
        print("Chave publica gerada com sucesso.")
    except Exception as e:
        print(f"Erro ao gerar chave publica via ssh-keygen: {e}")
        # Fallback para o arquivo se o ssh-keygen falhar
        pub_key_path = SCRIPT_DIR / "Chaves_Publicas.txt"
        ssh_public_key = read_file(pub_key_path) if pub_key_path.exists() else ""

    print(f"--- Iniciando tentativa de lancamento ---")
    print(f"ADs com suporte: {target_ad_names}")
    print(f"Imagem: {image_id}")
    print(f"Subnet: {target_subnet_id}")

    for ad_name in target_ad_names:
        print(f"Tentando no domínio: {ad_name}...")
        launch_details = oci.core.models.LaunchInstanceDetails(
            display_name="Oliveira-Labs-Automation-Host",
            compartment_id=root_compartment,
            availability_domain=ad_name,
            shape="VM.Standard.E2.1.Micro",
            create_vnic_details=oci.core.models.CreateVnicDetails(
                subnet_id=target_subnet_id,
                assign_public_ip=True,
                display_name="Automation-VNIC"
            ),
            source_details=oci.core.models.InstanceSourceViaImageDetails(
                image_id=image_id
            ),
            metadata={
                "user_data": encoded_user_data,
                "ssh_authorized_keys": ssh_public_key
            }
        )

        try:
            launch_response = compute.launch_instance(launch_details)
            instance = launch_response.data
            print(f"DONE: Instancia criada com SUCESSO no {ad_name}!")
            print(f"ID: {instance.id}")
            return # Sair do loop se conseguir
        except oci.exceptions.ServiceError as e:
            print(f"Falha no {ad_name}: {e.message}")
            if "LimitExceeded" in str(e) or "Out of host capacity" in str(e):
                continue # Tentar proximo AD
            else:
                print("Interrompendo devido a erro critico.")
                break

if __name__ == "__main__":
    run_orchestrator()
