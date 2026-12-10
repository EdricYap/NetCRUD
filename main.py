import sys
from crud_operations import (
    load_inventory,
    create_loopback,
    create_vlan,
    create_static_route,
    create_local_user,
    read_interfaces,
    read_routes_and_vlans,
    backup_running_config,
    update_interface_ip,
    update_interface_description,
    update_interface_state,
    delete_loopback,
    delete_vlan,
    delete_static_route,
    delete_local_user,
)


def select_target_devices(devices):
    """Allow selecting one, multiple (comma-separated), or all devices."""
    print("\nAvailable Devices:")
    for idx, dev in enumerate(devices, start=1):
        print(f"  [{idx}] {dev['name']} ({dev['host']})")
    print("  [A] All Devices")

    choice = input("\nSelect target device(s) (e.g., 1 or 1,2 or A): ").strip().upper()
    if choice == "A":
        return devices

    selected = []
    for part in choice.split(","):
        part = part.strip()
        if part.isdigit():
            index = int(part) - 1
            if 0 <= index < len(devices):
                selected.append(devices[index])
    if not selected:
        print("[WARN] No valid device selected.")
    return selected


def confirm_deletion(action_description):
    """Safety confirmation prompt required before executing Delete actions."""
    ans = input(f"Confirm deletion of {action_description}? (yes/no): ").strip().lower()
    return ans in ("y", "yes")


def handle_create(targets):
    print("\n--- CREATE MENU ---")
    print("  1. Create Loopback Interface with IP")
    print("  2. Create VLAN (Switch)")
    print("  3. Create Static Route")
    print("  4. Create Local Admin User")
    op = input("Choose Create operation (1-4): ").strip()

    if op == "1":
        lo_id = input("Loopback number (e.g., 10): ").strip()
        ip_addr = input("IP address (e.g., 10.10.10.1): ").strip()
        mask = input("Subnet mask (e.g., 255.255.255.0): ").strip()
        for dev in targets:
            create_loopback(dev, lo_id, ip_addr, mask)
    elif op == "2":
        vlan_id = input("VLAN ID (e.g., 20): ").strip()
        vlan_name = input("VLAN Name (e.g., AUTOMATION_VLAN): ").strip()
        for dev in targets:
            create_vlan(dev, vlan_id, vlan_name)
    elif op == "3":
        net = input("Destination network (e.g., 172.16.0.0): ").strip()
        mask = input("Destination mask (e.g., 255.255.0.0): ").strip()
        nh = input("Next-hop IP (e.g., 192.168.56.12): ").strip()
        for dev in targets:
            create_static_route(dev, net, mask, nh)
    elif op == "4":
        user = input("New admin username (e.g., netops): ").strip()
        pwd = input("Password/Secret (e.g., cisco123): ").strip()
        for dev in targets:
            create_local_user(dev, user, pwd)
    else:
        print("[WARN] Invalid Create option.")


def handle_read(targets):
    print("\n--- READ MENU ---")
    print("  1. Retrieve Interface Status (show ip interface brief)")
    print("  2. Fetch Routing Table & VLAN Database")
    print("  3. Backup Running-Config to Timestamped .txt File")
    op = input("Choose Read operation (1-3): ").strip()

    for dev in targets:
        if op == "1":
            read_interfaces(dev)
        elif op == "2":
            read_routes_and_vlans(dev)
        elif op == "3":
            backup_running_config(dev)
        else:
            print("[WARN] Invalid Read option.")
            break


def handle_update(targets):
    print("\n--- UPDATE MENU ---")
    print("  1. Modify Existing Interface IP & Subnet Mask")
    print("  2. Modify Interface Description")
    print("  3. Toggle Interface State (shutdown / no shutdown)")
    op = input("Choose Update operation (1-3): ").strip()

    if op == "1":
        iface = input("Interface name (e.g., Loopback10): ").strip()
        ip_addr = input("New IP address (e.g., 10.10.20.1): ").strip()
        mask = input("New subnet mask (e.g., 255.255.255.0): ").strip()
        for dev in targets:
            update_interface_ip(dev, iface, ip_addr, mask)
    elif op == "2":
        iface = input("Interface name (e.g., Loopback10): ").strip()
        desc = input("New description: ").strip()
        for dev in targets:
            update_interface_description(dev, iface, desc)
    elif op == "3":
        iface = input("Interface name (e.g., Loopback10): ").strip()
        state = input("Set state (up/down): ").strip().lower()
        admin_up = state == "up"
        for dev in targets:
            update_interface_state(dev, iface, admin_up=admin_up)
    else:
        print("[WARN] Invalid Update option.")


def handle_delete(targets):
    print("\n--- DELETE MENU ---")
    print("  1. Remove Loopback Interface")
    print("  2. Remove VLAN")
    print("  3. Remove Static Route")
    print("  4. Remove Non-Default Local User Account")
    op = input("Choose Delete operation (1-4): ").strip()

    if op == "1":
        lo_id = input("Loopback number to delete (e.g., 10): ").strip()
        if confirm_deletion(f"Loopback{lo_id}"):
            for dev in targets:
                delete_loopback(dev, lo_id)
    elif op == "2":
        vlan_id = input("VLAN ID to delete (e.g., 20): ").strip()
        if confirm_deletion(f"VLAN {vlan_id}"):
            for dev in targets:
                delete_vlan(dev, vlan_id)
    elif op == "3":
        net = input("Destination network (e.g., 172.16.0.0): ").strip()
        mask = input("Destination mask (e.g., 255.255.0.0): ").strip()
        nh = input("Next-hop IP (e.g., 192.168.56.12): ").strip()
        if confirm_deletion(f"static route {net} {mask} via {nh}"):
            for dev in targets:
                delete_static_route(dev, net, mask, nh)
    elif op == "4":
        user = input("Username to delete (cannot delete 'admin'): ").strip()
        if user.lower() == "admin":
            print("[ERROR] Refusing to delete primary management user 'admin'.")
            return
        if confirm_deletion(f"user '{user}'"):
            for dev in targets:
                delete_local_user(dev, user)
    else:
        print("[WARN] Invalid Delete option.")


def main():
    try:
        devices = load_inventory("devices.yaml")
    except FileNotFoundError:
        print("[FATAL] devices.yaml not found in current directory.")
        sys.exit(1)

    if not devices:
        print("[FATAL] No devices defined in devices.yaml.")
        sys.exit(1)

    while True:
        print("\n==============================================")
        print("   EVE-NG Automated Network CRUD Manager")
        print("==============================================")
        print("  [1] CREATE  (Loopback, VLAN, Route, User)")
        print("  [2] READ    (Interfaces, Routes/VLANs, Backup)")
        print("  [3] UPDATE  (Interface IP, Description, State)")
        print("  [4] DELETE  (Loopback, VLAN, Route, User)")
        print("  [0] EXIT")
        choice = input("\nSelect CRUD Operation: ").strip()

        if choice == "0":
            print("Exiting Network CRUD Manager.")
            break
        if choice not in ("1", "2", "3", "4"):
            print("[WARN] Invalid choice. Enter 0-4.")
            continue

        targets = select_target_devices(devices)
        if not targets:
            continue

        if choice == "1":
            handle_create(targets)
        elif choice == "2":
            handle_read(targets)
        elif choice == "3":
            handle_update(targets)
        elif choice == "4":
            handle_delete(targets)


if __name__ == "__main__":
    main()