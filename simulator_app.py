import math
import runpy
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

if False:  # Ensures PyInstaller bundles dependencies used by the viewer scripts
    import csv
    import matplotlib
    import matplotlib.animation
    import matplotlib.backends.backend_tkagg
    import matplotlib.pyplot
    import mpl_toolkits.mplot3d
    import numpy

# Handle child viewer execution when packaged as a standalone executable
if len(sys.argv) >= 3 and sys.argv[1] == "--run-viewer":
    viewer_path = sys.argv[2]
    sys.argv = [viewer_path] + sys.argv[3:]
    runpy.run_path(viewer_path, run_name="__main__")
    sys.exit(0)

bundle_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
IS_FROZEN = getattr(sys, "frozen", False)
NO_WINDOW = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

window = tk.Tk()
window.title("Manipulator Kinematics Simulator")
window.resizable(False, False)

# --- TOP OVERVIEW BANNER ---
header = ttk.Frame(window, padding=(14, 12, 14, 4))
header.pack(fill="x")
ttk.Label(
    header,
    text="Manipulator Kinematics & Rigid-Body Transformation Suite",
    font=("Segoe UI", 11, "bold"),
).pack(anchor="w")
ttk.Label(
    header,
    text="Pick a preset or enter custom values, then click Simulate to run the C++ solver and open the 3D/2D animation.",
    foreground="#444444",
).pack(anchor="w", pady=(2, 0))

notebook = ttk.Notebook(window)
notebook.pack(fill="both", expand=True, padx=12, pady=8)

status_var = tk.StringVar(value="Ready — choose a preset or enter custom parameters.")
status_bar = ttk.Label(
    window,
    textvariable=status_var,
    relief="sunken",
    anchor="w",
    padding=(10, 4),
)
status_bar.pack(fill="x", side="bottom")

viewer = None


def launch_simulation(exe_name, viewer_script, input_text, label):
    global viewer

    if viewer is not None and viewer.poll() is None:
        messagebox.showinfo(
            "Animation open",
            "Close the active Matplotlib animation window before running another simulation.",
        )
        return

    exe_path = bundle_dir / exe_name
    if not exe_path.exists():
        messagebox.showerror(
            "Missing executable",
            f"Could not find {exe_name} in {bundle_dir}.",
        )
        return

    try:
        status_var.set(f"Running {exe_name} numerical solver...")
        window.update_idletasks()
        subprocess.run(
            [str(exe_path)],
            input=input_text,
            text=True,
            capture_output=True,
            check=True,
            cwd=bundle_dir,
            creationflags=NO_WINDOW,
        )
        viewer_cmd = (
            [sys.executable, "--run-viewer", str(bundle_dir / viewer_script), "--view-only"]
            if IS_FROZEN
            else [sys.executable, str(bundle_dir / viewer_script), "--view-only"]
        )
        viewer = subprocess.Popen(viewer_cmd, cwd=bundle_dir)
        status_var.set(f"{label} animation open — close the plot window to run another test.")
    except subprocess.CalledProcessError as error:
        status_var.set("Error: C++ calculation failed.")
        messagebox.showerror(
            "Simulation failed",
            error.stderr.strip() or "The C++ calculation failed.",
        )
    except OSError as error:
        status_var.set("Error launching viewer.")
        messagebox.showerror("Could not start the program", str(error))


def parse_points(text_widget, dims):
    points = []
    for line_num, raw_line in enumerate(text_widget.get("1.0", "end").splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        parts = line.replace(",", " ").split()
        if len(parts) != dims:
            raise ValueError(f"Line {line_num}: expected {dims} numbers, got {len(parts)}.")
        coords = [float(val) for val in parts]
        if not all(math.isfinite(val) for val in coords):
            raise ValueError(f"Line {line_num}: enter finite numbers only.")
        points.append(coords)
    if not points:
        raise ValueError("Enter at least one point.")
    return points


def read_floats(entries_dict, keys):
    values = {}
    for key in keys:
        try:
            val = float(entries_dict[key].get())
        except ValueError:
            raise ValueError(f"Enter a valid number for '{key}'.")
        if not math.isfinite(val):
            raise ValueError(f"'{key}' must be a finite number.")
        values[key] = val
    return values


# ==========================================
# TAB 1: TWO-LINK PLANAR MANIPULATOR
# ==========================================
tab_arm = ttk.Frame(notebook, padding=12)
notebook.add(tab_arm, text="1. Two-Link Robot Arm")

ttk.Label(
    tab_arm,
    text="Computes 2-DOF planar forward kinematics from base (x0, y0) and joint angles (in degrees).",
    foreground="#444444",
).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))

arm_preset_frame = ttk.LabelFrame(tab_arm, text="Quick Examples", padding=8)
arm_preset_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))

arm_fields = [
    ("Base x (m)", "0"),
    ("Base y (m)", "0"),
    ("Link 1 length L1 (m)", "2"),
    ("Link 2 length L2 (m)", "1"),
    ("Shoulder angle θ1 (deg)", "90"),
    ("Elbow angle θ2 (deg)", "90"),
]
arm_entries = []
fk_preview_var = tk.StringVar()


def update_fk_preview(*_args):
    try:
        x0, y0, l1, l2, t1_deg, t2_deg = [float(e.get()) for e in arm_entries]
        t1 = math.radians(t1_deg)
        t12 = math.radians(t1_deg + t2_deg)
        xe = x0 + l1 * math.cos(t1) + l2 * math.cos(t12)
        ye = y0 + l1 * math.sin(t1) + l2 * math.sin(t12)
        fk_preview_var.set(f"Target End-Effector Position:  x = {xe:.3f} m,   y = {ye:.3f} m")
    except ValueError:
        fk_preview_var.set("Target End-Effector Position:  (enter valid numbers)")


for idx, (label, default) in enumerate(arm_fields, start=2):
    ttk.Label(tab_arm, text=label).grid(row=idx, column=0, padx=8, pady=5, sticky="w")
    entry = ttk.Entry(tab_arm, width=22)
    entry.insert(0, default)
    entry.bind("<KeyRelease>", update_fk_preview)
    entry.grid(row=idx, column=1, padx=8, pady=5, sticky="e")
    arm_entries.append(entry)


def apply_arm_preset(vals, desc):
    for entry, val in zip(arm_entries, vals):
        entry.delete(0, "end")
        entry.insert(0, str(val))
    update_fk_preview()
    status_var.set(f"Loaded preset: {desc}")


arm_presets = [
    ("90° Elbow Bend", [0, 0, 2, 1, 90, 90]),
    ("Extended Diagonal", [0, 0, 2.5, 1.5, 45, 15]),
    ("Offset Base Fold", [1, 0.5, 2, 1.5, 120, -75]),
]
for col, (name, vals) in enumerate(arm_presets):
    ttk.Button(
        arm_preset_frame,
        text=name,
        command=lambda v=vals, n=name: apply_arm_preset(v, n),
    ).grid(row=0, column=col, padx=4)

update_fk_preview()
ttk.Label(tab_arm, textvariable=fk_preview_var, font=("Segoe UI", 9, "bold")).grid(
    row=len(arm_fields) + 2, column=0, columnspan=2, pady=(10, 4)
)


def simulate_arm():
    try:
        values = [float(entry.get()) for entry in arm_entries]
    except ValueError:
        messagebox.showerror("Invalid input", "Enter a number in every box.")
        return

    if not all(math.isfinite(value) for value in values):
        messagebox.showerror("Invalid input", "Enter finite numbers only.")
        return

    input_text = " ".join(str(value) for value in values) + "\n"
    launch_simulation("arm.exe", "visualise_arm.py", input_text, "Two-Link Arm")


ttk.Button(tab_arm, text="Simulate Robot Arm", command=simulate_arm).grid(
    row=len(arm_fields) + 3, column=0, columnspan=2, pady=10
)


# ==========================================
# TAB 2: 2D HOMOGENEOUS TRANSFORMATIONS
# ==========================================
tab_2d = ttk.Frame(notebook, padding=12)
notebook.add(tab_2d, text="2. 2D Transformations")

ttk.Label(
    tab_2d,
    text="Applies SE(2) rigid-body transformations to a polyline or polygon (compare Op 3 vs Op 4).",
    foreground="#444444",
).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))

preset_2d_frame = ttk.LabelFrame(tab_2d, text="Quick Examples", padding=8)
preset_2d_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))

ttk.Label(tab_2d, text="Points (one 'x y' per line)").grid(
    row=2, column=0, padx=8, pady=5, sticky="nw"
)
points_2d_box = tk.Text(tab_2d, width=22, height=4)
points_2d_box.insert("1.0", "0 0\n2 0")
points_2d_box.grid(row=2, column=1, padx=8, pady=5, sticky="e")

ops_2d = [
    "1 - Translate",
    "2 - Rotate",
    "3 - Rotate, then Translate",
    "4 - Translate, then Rotate",
]
ttk.Label(tab_2d, text="Operation").grid(row=3, column=0, padx=8, pady=5, sticky="w")
op_2d_var = tk.StringVar(value=ops_2d[1])
op_2d_menu = ttk.Combobox(
    tab_2d, textvariable=op_2d_var, values=ops_2d, state="readonly", width=25
)
op_2d_menu.grid(row=3, column=1, padx=8, pady=5, sticky="e")

fields_2d = [
    ("dx", "1"),
    ("dy", "1"),
    ("Angle (degrees)", "90"),
    ("Pivot x", "0"),
    ("Pivot y", "0"),
]
entries_2d = {}

for idx, (label, default) in enumerate(fields_2d, start=4):
    ttk.Label(tab_2d, text=label).grid(row=idx, column=0, padx=8, pady=4, sticky="w")
    entry = ttk.Entry(tab_2d, width=22)
    entry.insert(0, default)
    entry.grid(row=idx, column=1, padx=8, pady=4, sticky="e")
    entries_2d[label] = entry


def update_2d_fields(_event=None):
    choice = int(op_2d_var.get()[0])
    trans_state = "normal" if choice in (1, 3, 4) else "disabled"
    rot_state = "normal" if choice in (2, 3, 4) else "disabled"
    entries_2d["dx"].config(state=trans_state)
    entries_2d["dy"].config(state=trans_state)
    entries_2d["Angle (degrees)"].config(state=rot_state)
    entries_2d["Pivot x"].config(state=rot_state)
    entries_2d["Pivot y"].config(state=rot_state)


op_2d_menu.bind("<<ComboboxSelected>>", update_2d_fields)
update_2d_fields()


def apply_2d_preset(pts_str, op_idx, vals_dict, desc):
    points_2d_box.delete("1.0", "end")
    points_2d_box.insert("1.0", pts_str)
    op_2d_var.set(ops_2d[op_idx])
    update_2d_fields()
    for k, v in vals_dict.items():
        prev_state = str(entries_2d[k].cget("state"))
        entries_2d[k].config(state="normal")
        entries_2d[k].delete(0, "end")
        entries_2d[k].insert(0, str(v))
        entries_2d[k].config(state=prev_state)
    status_var.set(f"Loaded preset: {desc}")


presets_2d = [
    ("90° Pivot Sweep", "0 0\n2 0", 1, {"Angle (degrees)": 90, "Pivot x": 0, "Pivot y": 0}),
    ("Rotate → Translate", "0 0\n2 0\n1 1.5\n0 0", 2, {"dx": 2, "dy": 1, "Angle (degrees)": 60, "Pivot x": 0, "Pivot y": 0}),
    ("Translate → Rotate", "0 0\n2 0\n1 1.5\n0 0", 3, {"dx": 2, "dy": 1, "Angle (degrees)": 60, "Pivot x": 0, "Pivot y": 0}),
]
for col, (name, pts, op_idx, vdict) in enumerate(presets_2d):
    ttk.Button(
        preset_2d_frame,
        text=name,
        command=lambda p=pts, o=op_idx, v=vdict, n=name: apply_2d_preset(p, o, v, n),
    ).grid(row=0, column=col, padx=4)


def simulate_2d():
    try:
        points = parse_points(points_2d_box, dims=2)
        choice = int(op_2d_var.get()[0])
        active_keys = []
        if choice in (1, 3, 4):
            active_keys += ["dx", "dy"]
        if choice in (2, 3, 4):
            active_keys += ["Angle (degrees)", "Pivot x", "Pivot y"]
        vals = read_floats(entries_2d, active_keys)
    except ValueError as err:
        messagebox.showerror("Invalid input", str(err))
        return

    if choice == 1:
        params = [vals["dx"], vals["dy"]]
    elif choice == 2:
        params = [vals["Angle (degrees)"], vals["Pivot x"], vals["Pivot y"]]
    elif choice == 3:
        params = [vals["Angle (degrees)"], vals["dx"], vals["dy"], vals["Pivot x"], vals["Pivot y"]]
    else:
        params = [vals["dx"], vals["dy"], vals["Angle (degrees)"], vals["Pivot x"], vals["Pivot y"]]

    lines = [str(len(points))]
    lines.extend(f"{x} {y}" for x, y in points)
    lines.append(str(choice))
    lines.append(" ".join(str(p) for p in params))
    launch_simulation("kinematics.exe", "visualise.py", "\n".join(lines) + "\n", "2D Kinematics")


ttk.Button(tab_2d, text="Simulate 2D Transformation", command=simulate_2d).grid(
    row=len(fields_2d) + 4, column=0, columnspan=2, pady=12
)


# ==========================================
# TAB 3: 3D HOMOGENEOUS TRANSFORMATIONS
# ==========================================
tab_3d = ttk.Frame(notebook, padding=12)
notebook.add(tab_3d, text="3. 3D Transformations")

ttk.Label(
    tab_3d,
    text="Applies SE(3) translations and Roll-Pitch-Yaw (Rx, Ry, Rz) rotations in 3D space.",
    foreground="#444444",
).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))

preset_3d_frame = ttk.LabelFrame(tab_3d, text="Quick Examples", padding=8)
preset_3d_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 10))

ttk.Label(tab_3d, text="Points (one 'x y z' per line)").grid(
    row=2, column=0, padx=8, pady=5, sticky="nw"
)
points_3d_box = tk.Text(tab_3d, width=22, height=4)
points_3d_box.insert("1.0", "0 0 0\n2 0 0")
points_3d_box.grid(row=2, column=1, padx=8, pady=5, sticky="e")

ttk.Label(tab_3d, text="Operation").grid(row=3, column=0, padx=8, pady=5, sticky="w")
op_3d_var = tk.StringVar(value=ops_2d[1])
op_3d_menu = ttk.Combobox(
    tab_3d, textvariable=op_3d_var, values=ops_2d, state="readonly", width=25
)
op_3d_menu.grid(row=3, column=1, padx=8, pady=5, sticky="e")

fields_3d = [
    ("dx", "1"),
    ("dy", "1"),
    ("dz", "1"),
    ("Roll Rx (degrees)", "0"),
    ("Pitch Ry (degrees)", "0"),
    ("Yaw Rz (degrees)", "90"),
    ("Pivot x", "0"),
    ("Pivot y", "0"),
    ("Pivot z", "0"),
]
entries_3d = {}

for idx, (label, default) in enumerate(fields_3d, start=4):
    ttk.Label(tab_3d, text=label).grid(row=idx, column=0, padx=8, pady=3, sticky="w")
    entry = ttk.Entry(tab_3d, width=22)
    entry.insert(0, default)
    entry.grid(row=idx, column=1, padx=8, pady=3, sticky="e")
    entries_3d[label] = entry


def update_3d_fields(_event=None):
    choice = int(op_3d_var.get()[0])
    trans_state = "normal" if choice in (1, 3, 4) else "disabled"
    rot_state = "normal" if choice in (2, 3, 4) else "disabled"
    for key in ("dx", "dy", "dz"):
        entries_3d[key].config(state=trans_state)
    for key in (
        "Roll Rx (degrees)",
        "Pitch Ry (degrees)",
        "Yaw Rz (degrees)",
        "Pivot x",
        "Pivot y",
        "Pivot z",
    ):
        entries_3d[key].config(state=rot_state)


op_3d_menu.bind("<<ComboboxSelected>>", update_3d_fields)
update_3d_fields()


def apply_3d_preset(pts_str, op_idx, vals_dict, desc):
    points_3d_box.delete("1.0", "end")
    points_3d_box.insert("1.0", pts_str)
    op_3d_var.set(ops_2d[op_idx])
    update_3d_fields()
    for k, v in vals_dict.items():
        prev_state = str(entries_3d[k].cget("state"))
        entries_3d[k].config(state="normal")
        entries_3d[k].delete(0, "end")
        entries_3d[k].insert(0, str(v))
        entries_3d[k].config(state=prev_state)
    status_var.set(f"Loaded preset: {desc}")


presets_3d = [
    ("90° Yaw Sweep", "0 0 0\n2 0 0", 1, {"Roll Rx (degrees)": 0, "Pitch Ry (degrees)": 0, "Yaw Rz (degrees)": 90, "Pivot x": 0, "Pivot y": 0, "Pivot z": 0}),
    ("3D Screw Lift", "0 0 0\n2 0 0\n2 1 0", 2, {"dx": 0, "dy": 0, "dz": 2, "Roll Rx (degrees)": 0, "Pitch Ry (degrees)": 0, "Yaw Rz (degrees)": 90, "Pivot x": 0, "Pivot y": 0, "Pivot z": 0}),
    ("Multi-Axis RPY", "1 0 0\n1 2 0\n0 2 1", 1, {"Roll Rx (degrees)": 30, "Pitch Ry (degrees)": 45, "Yaw Rz (degrees)": 60, "Pivot x": 0, "Pivot y": 0, "Pivot z": 0}),
]
for col, (name, pts, op_idx, vdict) in enumerate(presets_3d):
    ttk.Button(
        preset_3d_frame,
        text=name,
        command=lambda p=pts, o=op_idx, v=vdict, n=name: apply_3d_preset(p, o, v, n),
    ).grid(row=0, column=col, padx=4)


def simulate_3d():
    try:
        points = parse_points(points_3d_box, dims=3)
        choice = int(op_3d_var.get()[0])
        active_keys = []
        if choice in (1, 3, 4):
            active_keys += ["dx", "dy", "dz"]
        if choice in (2, 3, 4):
            active_keys += [
                "Roll Rx (degrees)",
                "Pitch Ry (degrees)",
                "Yaw Rz (degrees)",
                "Pivot x",
                "Pivot y",
                "Pivot z",
            ]
        vals = read_floats(entries_3d, active_keys)
    except ValueError as err:
        messagebox.showerror("Invalid input", str(err))
        return

    rot = [vals.get("Roll Rx (degrees)", 0), vals.get("Pitch Ry (degrees)", 0), vals.get("Yaw Rz (degrees)", 0)]
    trans = [vals.get("dx", 0), vals.get("dy", 0), vals.get("dz", 0)]
    piv = [vals.get("Pivot x", 0), vals.get("Pivot y", 0), vals.get("Pivot z", 0)]

    if choice == 1:
        params = trans
    elif choice == 2:
        params = rot + piv
    elif choice == 3:
        params = rot + trans + piv
    else:
        params = trans + rot + piv

    lines = [str(len(points))]
    lines.extend(f"{x} {y} {z}" for x, y, z in points)
    lines.append(str(choice))
    lines.append(" ".join(str(p) for p in params))
    launch_simulation("kinematics3d.exe", "visualise3d.py", "\n".join(lines) + "\n", "3D Kinematics")


ttk.Button(tab_3d, text="Simulate 3D Transformation", command=simulate_3d).grid(
    row=len(fields_3d) + 4, column=0, columnspan=2, pady=12
)

window.mainloop()