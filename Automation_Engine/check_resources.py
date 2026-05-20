import oci
import configparser
from pathlib import Path

def check():
    config_path = Path("script/oci_config")
    config = oci.config.from_file(str(config_path))
    root = config['tenancy']
    
    compute = oci.core.ComputeClient(config)
    identity = oci.identity.IdentityClient(config)
    network = oci.core.VirtualNetworkClient(config)
    
    print("--- Diagnostico Oliveira Labs ---")
    
    # Check ADs and Shapes
    ads = identity.list_availability_domains(root).data
    for ad in ads:
        shapes = [s.shape for s in compute.list_shapes(root, availability_domain=ad.name).data if "Micro" in s.shape]
        print(f"AD: {ad.name} | Shapes Micro: {shapes}")
        
    # Check Images for Micro
    images = compute.list_images(root, shape="VM.Standard.E2.1.Micro").data
    print(f"\nImagens encontradas para Micro: {len(images)}")
    for img in images[:3]:
        print(f"  - {img.display_name} ({img.id})")
        
    # Check Subnet
    s_id = "ocid1.subnet.oc1.sua-regiao.aaaaaaaasua-subnet-ocid-aqui"
    try:
        subnet = network.get_subnet(s_id).data
        print(f"\nSubnet OK: {subnet.display_name} no compartimento {subnet.compartment_id}")
    except Exception as e:
        print(f"\nErro ao acessar Subnet: {e}")

if __name__ == "__main__":
    check()
