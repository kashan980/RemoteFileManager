import os
import shutil
import tarfile
import logging
import datetime
import tkinter as tk
from tkinter import messagebox, simpledialog, scrolledtext
import paramiko # The library for REAL SSH connections

# --- CONFIGURATION ---
LOCAL_DIR = "local_storage"
BACKUP_DIR = "backups"
LOG_FILE = "system_activity.log"

# --- SETUP UTILS ---
def setup_environment():
    for folder in [LOCAL_DIR, BACKUP_DIR]:
        if not os.path.exists(folder):
            os.makedirs(folder)
    if not os.path.exists(f"{LOCAL_DIR}/document.txt"):
        with open(f"{LOCAL_DIR}/document.txt", "w") as f: f.write("Real File Transfer Test.")

# --- GUI APPLICATION CLASS ---
class FileManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("OS Project: REAL Remote File Manager (Complete)")
        self.root.geometry("1000x700") # Thora size barhaya taake buttons pure ayen
        
        setup_environment()
        self.setup_logging()
        self.sftp = None 
        self.ssh_client = None

        # --- LAYOUT FRAMES ---
        top_frame = tk.Frame(root)
        top_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Left Side: LOCAL
        self.local_frame = tk.LabelFrame(top_frame, text=f"Local Storage ({LOCAL_DIR})", bg="#e1e1e1")
        self.local_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        self.local_list = tk.Listbox(self.local_frame, selectmode=tk.SINGLE)
        self.local_list.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Local Buttons
        btn_frame_local = tk.Frame(self.local_frame)
        btn_frame_local.pack(fill=tk.X, padx=5, pady=5)
        
        # Row 1 Buttons
        tk.Button(btn_frame_local, text="Refresh", command=self.refresh_local).pack(side=tk.LEFT)
        tk.Button(btn_frame_local, text="Lock", command=self.lock_file, bg="#ffcccc").pack(side=tk.LEFT, padx=2)
        tk.Button(btn_frame_local, text="Unlock", command=self.unlock_file).pack(side=tk.LEFT, padx=2)
        tk.Button(btn_frame_local, text="Delete", command=self.delete_local_file, bg="red", fg="white").pack(side=tk.RIGHT, padx=2)
        
        # Row 2 Buttons (New Frame)
        btn_frame_local_2 = tk.Frame(self.local_frame)
        btn_frame_local_2.pack(fill=tk.X, padx=5, pady=5)
        tk.Button(btn_frame_local_2, text="Create Exe", command=self.create_exe).pack(side=tk.LEFT) # ADDED BACK
        tk.Button(btn_frame_local_2, text="Backup All", command=self.create_backup, bg="#ccffcc").pack(side=tk.RIGHT)

        # Right Side: REMOTE (REAL SFTP)
        self.remote_frame = tk.LabelFrame(top_frame, text="Remote Server (SFTP) - Not Connected", bg="#d1e7dd")
        self.remote_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5)
        
        self.remote_list = tk.Listbox(self.remote_frame, selectmode=tk.SINGLE)
        self.remote_list.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Remote Buttons
        btn_frame_remote = tk.Frame(self.remote_frame)
        btn_frame_remote.pack(fill=tk.X, padx=5, pady=5)
        self.btn_connect = tk.Button(btn_frame_remote, text="CONNECT SERVER", command=self.connect_ssh, bg="orange")
        self.btn_connect.pack(side=tk.LEFT)
        tk.Button(btn_frame_remote, text="Refresh", command=self.refresh_remote).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame_remote, text="<-- UPLOAD", command=self.upload_file, bg="#3399ff", fg="white").pack(side=tk.RIGHT)

        # Bottom Frame: LOGS
        log_frame = tk.LabelFrame(root, text="System Activity Logs")
        log_frame.pack(fill=tk.BOTH, expand=False, padx=10, pady=10)
        
        self.log_display = scrolledtext.ScrolledText(log_frame, height=8, state='disabled', bg="#222", fg="#0f0")
        self.log_display.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.refresh_local()
        self.log_action("SYSTEM", "Ready. Please Connect to SFTP Server.")

    # --- LOGGING ---
    def setup_logging(self):
        logging.basicConfig(filename=LOG_FILE, level=logging.INFO, format='%(asctime)s - %(message)s')

    def log_action(self, action, details):
        msg = f"[{action}] {details}"
        logging.info(msg)
        self.log_display.config(state='normal')
        self.log_display.insert(tk.END, f"{datetime.datetime.now().strftime('%H:%M:%S')} - {msg}\n")
        self.log_display.see(tk.END)
        self.log_display.config(state='disabled')

    # --- REAL SSH CONNECTION ---
    def connect_ssh(self):
        host = simpledialog.askstring("SFTP Connect", "Enter Host IP (e.g., 127.0.0.1):", initialvalue="127.0.0.1")
        user = simpledialog.askstring("SFTP Connect", "Enter SSH Username (e.g., kali):", initialvalue="kali")
        password = simpledialog.askstring("SFTP Connect", "Enter SSH Password:", show='*')
        
        if not (host and user and password): return

        try:
            self.ssh_client = paramiko.SSHClient()
            self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            # Updated to Port 222 as per your settings
            self.ssh_client.connect(host, port=222, username=user, password=password)
            self.sftp = self.ssh_client.open_sftp()
            
            self.remote_frame.config(text=f"Connected to {user}@{host}:222")
            self.btn_connect.config(bg="green", text="Connected")
            self.log_action("CONNECTION", f"Successfully connected to {host}")
            self.refresh_remote()
            
        except Exception as e:
            self.log_action("CONN_ERROR", str(e))
            messagebox.showerror("Connection Failed", f"Could not connect: {str(e)}")

    # --- FILE OPERATIONS ---
    def refresh_local(self):
        self.local_list.delete(0, tk.END)
        try:
            for f in os.listdir(LOCAL_DIR): self.local_list.insert(tk.END, f)
        except Exception as e: self.log_action("ERROR", str(e))

    def refresh_remote(self):
        if not self.sftp: return
        self.remote_list.delete(0, tk.END)
        try:
            files = self.sftp.listdir('.') 
            for f in files: self.remote_list.insert(tk.END, f)
        except Exception as e: self.log_action("REMOTE_ERROR", str(e))

    def upload_file(self):
        if not self.sftp:
            messagebox.showerror("Error", "Not connected to server!")
            return
        filename = self.local_list.get(tk.ACTIVE)
        if not filename: return
        local_path = os.path.join(LOCAL_DIR, filename)
        remote_path = filename
        try:
            self.sftp.put(local_path, remote_path)
            self.log_action("UPLOAD", f"Sent {filename} to Server")
            self.refresh_remote()
            messagebox.showinfo("Success", "File Uploaded via SFTP!")
        except Exception as e:
            self.log_action("UPLOAD_FAIL", str(e))

    def lock_file(self):
        filename = self.local_list.get(tk.ACTIVE)
        if not filename: return
        pwd = simpledialog.askstring("Security", "Enter Admin Password:")
        if pwd != "admin": return
        os.chmod(os.path.join(LOCAL_DIR, filename), 0o000)
        self.log_action("LOCK", f"Locked {filename}")

    def unlock_file(self):
        filename = self.local_list.get(tk.ACTIVE)
        if not filename: return
        os.chmod(os.path.join(LOCAL_DIR, filename), 0o777)
        self.log_action("UNLOCK", f"Unlocked {filename}")

    def create_backup(self):
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        backup_name = f"backup_{timestamp}.tar.gz"
        with tarfile.open(os.path.join(BACKUP_DIR, backup_name), "w:gz") as tar:
            tar.add(LOCAL_DIR, arcname="files")
        self.log_action("BACKUP", f"Created {backup_name}")
        messagebox.showinfo("Backup", "System Backup Complete")
        
    # --- MISSING FEATURES ADDED BACK ---
    def delete_local_file(self):
        filename = self.local_list.get(tk.ACTIVE)
        if not filename: return
        confirm = messagebox.askyesno("Delete", f"Are you sure you want to DELETE {filename}?")
        if confirm:
            try:
                os.remove(os.path.join(LOCAL_DIR, filename))
                self.log_action("DELETE", f"Deleted local file: {filename}")
                self.refresh_local()
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def create_exe(self):
        name = simpledialog.askstring("Create Exe", "Enter filename (e.g., script.sh):")
        if name:
            path = os.path.join(LOCAL_DIR, name)
            with open(path, "w") as f: f.write("#!/bin/bash\necho 'This is a simulated EXE/Script'")
            os.chmod(path, 0o755) # Make executable (rwx for owner)
            self.log_action("CREATE_EXE", f"Created executable: {name}")
            self.refresh_local()

if __name__ == "__main__":
    root = tk.Tk()
    app = FileManagerApp(root)
    root.mainloop()
