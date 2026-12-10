import os
from datetime import datetime
import yaml
from netmiko import (
    ConnectHandler,
    NetmikoTimeoutException,
    NetmikoAuthenticationException,
)


def load_inventory(filepath="devices.yaml"):
    """Load device inventory from an external YAML file."""
    with open(filepath, "r", encoding="utf-8") as file:
        data = yaml.safe_load(file)
    return data.get("devices", [])


def connect_device(device):
    """Establish an SSH session using Netmiko with legacy Cisco IOS kex support."""
    conn_params = {
        "device_type": device["device_type"],
        "host": device["host"],
        "username": device["username"],
        "password": device["password"],
        "secret": device.get("secret", ""),
        "conn_timeout": 15,
        "disabled_algorithms": {
            "kex": [],
            "ciphers": [],
            "mac": [],
            "keys": [],
        },
    }
    try:
        connection = ConnectHandler(**conn_params)
        if conn_params["secret"]:
            connection.enable()
        return connection
    except NetmikoTimeoutException:
        print(f"[ERROR] {device['name']} ({device['host']}): Connection timed out.")
    except NetmikoAuthenticationException:
        print(f"[ERROR] {device['name']} ({device['host']}): Authentication failed.")
    except Exception as exc:
        print(f"[ERROR] {device['name']} ({device['host']}): Unexpected error - {exc}")
    return None


def _apply_verify_and_save(conn, device_name, config_commands, verify_command):
    """Push config set, persist to NVRAM via save_config(), and verify state."""
    output = conn.send_config_set(config_commands)
    print(f"\n--- [{device_name}] Configuration Output ---")
    print(output)

    print(f"[{device_name}] Saving configuration to NVRAM...")
    save_out = conn.save_config()
    print(save_out)

    print(f"--- [{device_name}] Post-Change Verification ({verify_command}) ---")
    verify_out = conn.send_command(verify_command)
    print(verify_out)


# ==============================================================================
# CREATE OPERATIONS (send_config_set)
# ==============================================================================

def create_loopback(device, loopback_id, ip_addr, mask):
    conn = connect_device(device)
    if not conn:
        return
    try:
        cmds = [
            f"interface Loopback{loopback_id}",
            f"ip address {ip_addr} {mask}",
            "description Provisioned by Netmiko CRUD Tool",
            "no shutdown",
        ]
        _apply_verify_and_save(conn, device["name"], cmds, "show ip interface brief")
    finally:
        conn.disconnect()


def create_vlan(device, vlan_id, vlan_name):
    conn = connect_device(device)
    if not conn:
        return
    try:
        cmds = [
            f"vlan {vlan_id}",
            f"name {vlan_name}",
        ]
        output = conn.send_config_set(cmds)
        # Fallback for older Cisco 3725 NM-16ESW IOS images using vlan database
        if "Invalid input" in output:
            db_cmds = [
                "vlan database",
                f"vlan {vlan_id} name {vlan_name}",
                "exit",
            ]
            output = conn.send_config_set(db_cmds, enter_config_mode=False)
        print(f"\n--- [{device['name']}] VLAN Output ---\n{output}")
        conn.save_config()
        verify_out = conn.send_command("show vlan-switch brief")
        if "Invalid input" in verify_out:
            verify_out = conn.send_command("show vlan brief")
        print(f"--- [{device['name']}] Post-Change Verification ---\n{verify_out}")
    finally:
        conn.disconnect()


def create_static_route(device, network, mask, next_hop):
    conn = connect_device(device)
    if not conn:
        return
    try:
        cmds = [f"ip route {network} {mask} {next_hop}"]
        _apply_verify_and_save(conn, device["name"], cmds, "show ip route static")
    finally:
        conn.disconnect()


def create_local_user(device, username, password, privilege=15):
    conn = connect_device(device)
    if not conn:
        return
    try:
        cmds = [f"username {username} privilege {privilege} secret {password}"]
        _apply_verify_and_save(
            conn, device["name"], cmds, "show running-config | include ^username"
        )
    finally:
        conn.disconnect()


# ==============================================================================
# READ OPERATIONS (send_command)
# ==============================================================================

def read_interfaces(device):
    conn = connect_device(device)
    if not conn:
        return
    try:
        output = conn.send_command("show ip interface brief")
        print(f"\n=== [{device['name']}] Interface Status ===")
        print(output)
    finally:
        conn.disconnect()


def read_routes_and_vlans(device):
    conn = connect_device(device)
    if not conn:
        return
    try:
        print(f"\n=== [{device['name']}] Routing Table ===")
        print(conn.send_command("show ip route"))

        vlan_out = conn.send_command("show vlan-switch brief")
        if "Invalid input" in vlan_out:
            vlan_out = conn.send_command("show vlan brief")
        if "Invalid input" not in vlan_out:
            print(f"\n=== [{device['name']}] VLAN Database ===")
            print(vlan_out)
    finally:
        conn.disconnect()


def backup_running_config(device, backup_dir="backups"):
    conn = connect_device(device)
    if not conn:
        return
    try:
        os.makedirs(backup_dir, exist_ok=True)
        running_cfg = conn.send_command("show running-config")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(backup_dir, f"{device['name']}_backup_{timestamp}.txt")
        with open(filename, "w", encoding="utf-8") as file:
            file.write(running_cfg)
        print(f"[SUCCESS] [{device['name']}] Running-config backed up to: {filename}")
    finally:
        conn.disconnect()


# ==============================================================================
# UPDATE OPERATIONS (send_config_set)
# ==============================================================================

def update_interface_ip(device, interface_name, new_ip, new_mask):
    conn = connect_device(device)
    if not conn:
        return
    try:
        cmds = [
            f"interface {interface_name}",
            f"ip address {new_ip} {new_mask}",
            "no shutdown",
        ]
        _apply_verify_and_save(
            conn, device["name"], cmds, f"show running-config interface {interface_name}"
        )
    finally:
        conn.disconnect()


def update_interface_description(device, interface_name, description):
    conn = connect_device(device)
    if not conn:
        return
    try:
        cmds = [
            f"interface {interface_name}",
            f"description {description}",
        ]
        _apply_verify_and_save(
            conn, device["name"], cmds, f"show interfaces {interface_name} description"
        )
    finally:
        conn.disconnect()


def update_interface_state(device, interface_name, admin_up=True):
    conn = connect_device(device)
    if not conn:
        return
    try:
        state_cmd = "no shutdown" if admin_up else "shutdown"
        cmds = [
            f"interface {interface_name}",
            state_cmd,
        ]
        _apply_verify_and_save(conn, device["name"], cmds, "show ip interface brief")
    finally:
        conn.disconnect()


# ==============================================================================
# DELETE OPERATIONS (send_config_set)
# ==============================================================================

def delete_loopback(device, loopback_id):
    conn = connect_device(device)
    if not conn:
        return
    try:
        cmds = [f"no interface Loopback{loopback_id}"]
        _apply_verify_and_save(conn, device["name"], cmds, "show ip interface brief")
    finally:
        conn.disconnect()


def delete_vlan(device, vlan_id):
    conn = connect_device(device)
    if not conn:
        return
    try:
        cmds = [f"no vlan {vlan_id}"]
        output = conn.send_config_set(cmds)
        if "Invalid input" in output:
            db_cmds = [
                "vlan database",
                f"no vlan {vlan_id}",
                "exit",
            ]
            output = conn.send_config_set(db_cmds, enter_config_mode=False)
        print(f"\n--- [{device['name']}] VLAN Delete Output ---\n{output}")
        conn.save_config()
        verify_out = conn.send_command("show vlan-switch brief")
        if "Invalid input" in verify_out:
            verify_out = conn.send_command("show vlan brief")
        print(f"--- [{device['name']}] Post-Change Verification ---\n{verify_out}")
    finally:
        conn.disconnect()


def delete_static_route(device, network, mask, next_hop):
    conn = connect_device(device)
    if not conn:
        return
    try:
        cmds = [f"no ip route {network} {mask} {next_hop}"]
        _apply_verify_and_save(conn, device["name"], cmds, "show ip route static")
    finally:
        conn.disconnect()


def delete_local_user(device, username):
    conn = connect_device(device)
    if not conn:
        return
    try:
        cmds = [f"no username {username}"]
        _apply_verify_and_save(
            conn, device["name"], cmds, "show running-config | include ^username"
        )
    finally:
        conn.disconnect()