# EVE-NG Automated Network CRUD Manager

A Python network automation tool using **Netmiko** and **PyYAML** to manage Cisco IOS routers and switches inside an **EVE-NG** lab (hosted on Oracle VirtualBox). It supports full **CRUD (Create, Read, Update, Delete)** operations across multiple devices at the same time via both an interactive **CLI menu** and a local **Web UI dashboard**.

---

## Project Structure

```text
netauto-crud/
├── app.py                  # Local HTTP server connecting the Web UI to Python
├── crud_operations.py      # Netmiko SSH logic, config persistence, and backups
├── devices.yaml            # Device inventory (IPs, credentials, device types)
├── index.html              # Web UI dashboard layout
├── main.py                 # Terminal-based interactive CLI menu
├── style.css               # Web UI styling
├── Network-CRUD-Lab.unl    # Exported EVE-NG lab topology file
├── Technical_Report.pdf    # Project documentation and test screenshots
├── README.md               # Setup and usage guide
└── backups/                # Saved timestamped running-config .txt files