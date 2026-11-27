import math
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

folder = Path(__file__).resolve().parent

window = tk.Tk()
window.title("Manipulator Kinematics Simulator")

notebook = ttk.Notebook(window)
notebook.pack(fill="both", expand=True, padx=10, pady=10)

viewer = None


def launch_simulation(exe_name, viewer_script, input_text):
    global viewer

    if viewer is not None and viewer.poll() is None:
        messagebox.showinfo(
            "Animation open",
            "Close the animation window before simulating again.",
        )
        return

    exe_path = folder / exe_name
    if not exe_path.exists():
        messagebox.showerror(
            "Missing executable",
            f"Could not find {exe_name} in {folder}.\nCompile its .cpp file first.",
        )
        return

    try:
        subprocess.run(
            [str(exe_path)],
            input=input_text,
            text=True,
            capture_output=True,
            check=True,
            cwd=folder,
        )
        viewer = subprocess.Popen(
            [sys.executable, str(folder / viewer_script), "--view-only"],
            cwd=folder,
        )
    except subprocess.CalledProcessError as error:
        messagebox.showerror(
            "Simulation failed",
            error.stderr.strip() or "The C++ calculation failed.",
        )
    except OSError as error:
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


# --- TAB 1: TWO-LINK ARM ---
tab_arm = ttk.Frame(notebook, padding=12)
notebook.add(tab_arm, text="Two-Link Arm")

arm_fields = [
    ("Base x", "0"),
    ("Base y", "0"),
    ("Link 1 length", "2"),
    ("Link 2 length", "1"),
    ("Shoulder angle (degrees)", "90"),
    ("Elbow angle (degrees)", "90"),
]
arm_entries = []

for row, (label, default) in enumerate(arm_fields):
    ttk.Label(tab_arm, text=label).grid(row=row, column=0, padx=12, pady=6, sticky="w")
    entry = ttk.Entry(tab_arm, width=22)
    entry.insert(0, default)
    entry.grid(row=row, column=1, padx=12, pady=6)
    arm_entries.append(entry)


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
    launch_simulation("arm.exe", "visualise_arm.py", input_text)


ttk.Button(tab_arm, text="Simulate Arm", command=simulate_arm).grid(
    row=len(arm_fields), column=0, columnspan=2, pady=15
)


# --- TAB 2: 2D TRANSFORMATIONS ---
tab_2d = ttk.Frame(notebook, padding=12)
notebook.add(tab_2d, text="2D Transformations")

ttk.Label(tab_2d, text="Points (one 'x y' per line)").grid(
    row=0, column=0, padx=12, pady=6, sticky="nw"
)
points_2d_box = tk.Text(tab_2d, width=22, height=4)
points_2d_box.insert("1.0", "0 0\n2 0")
points_2d_box.grid(row=0, column=1, padx=12, pady=6)

ops_2d = [
    "1 - Translate",
    "2 - Rotate",
    "3 - Rotate, then Translate",
    "4 - Translate, then Rotate",
]
ttk.Label(tab_2d, text="Operation").grid(row=1, column=0, padx=12, pady=6, sticky="w")
op_2d_var = tk.StringVar(value=ops_2d[1])
op_2d_menu = ttk.Combobox(
    tab_2d, textvariable=op_2d_var, values=ops_2d, state="readonly", width=25
)
op_2d_menu.grid(row=1, column=1, padx=12, pady=6)

fields_2d = [
    ("dx", "1"),
    ("dy", "1"),
    ("Angle (degrees)", "90"),
    ("Pivot x", "0"),
    ("Pivot y", "0"),
]
entries_2d = {}

for idx, (label, default) in enumerate(fields_2d, start=2):
    ttk.Label(tab_2d, text=label).grid(row=idx, column=0, padx=12, pady=5, sticky="w")
    entry = ttk.Entry(tab_2d, width=22)
    entry.insert(0, default)
    entry.grid(row=idx, column=1, padx=12, pady=5)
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
        params = [
            vals["Angle (degrees)"],
            vals["dx"],
            vals["dy"],
            vals["Pivot x"],
            vals["Pivot y"],
        ]
    else:
        params = [
            vals["dx"],
            vals["dy"],
            vals["Angle (degrees)"],
            vals["Pivot x"],
            vals["Pivot y"],
        ]

    lines = [str(len(points))]
    lines.extend(f"{x} {y}" for x, y in points)
    lines.append(str(choice))
    lines.append(" ".join(str(p) for p in params))
    launch_simulation("kinematics.exe", "visualise.py", "\n".join(lines) + "\n")


ttk.Button(tab_2d, text="Simulate 2D", command=simulate_2d).grid(
    row=len(fields_2d) + 2, column=0, columnspan=2, pady=15
)


# --- TAB 3: 3D TRANSFORMATIONS ---
tab_3d = ttk.Frame(notebook, padding=12)
notebook.add(tab_3d, text="3D Transformations")

ttk.Label(tab_3d, text="Points (one 'x y z' per line)").grid(
    row=0, column=0, padx=12, pady=6, sticky="nw"
)
points_3d_box = tk.Text(tab_3d, width=22, height=4)
points_3d_box.insert("1.0", "0 0 0\n2 0 0")
points_3d_box.grid(row=0, column=1, padx=12, pady=6)

ttk.Label(tab_3d, text="Operation").grid(row=1, column=0, padx=12, pady=6, sticky="w")
op_3d_var = tk.StringVar(value=ops_2d[1])
op_3d_menu = ttk.Combobox(
    tab_3d, textvariable=op_3d_var, values=ops_2d, state="readonly", width=25
)
op_3d_menu.grid(row=1, column=1, padx=12, pady=6)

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

for idx, (label, default) in enumerate(fields_3d, start=2):
    ttk.Label(tab_3d, text=label).grid(row=idx, column=0, padx=12, pady=4, sticky="w")
    entry = ttk.Entry(tab_3d, width=22)
    entry.insert(0, default)
    entry.grid(row=idx, column=1, padx=12, pady=4)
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
    launch_simulation("kinematics3d.exe", "visualise3d.py", "\n".join(lines) + "\n")


ttk.Button(tab_3d, text="Simulate 3D", command=simulate_3d).grid(
    row=len(fields_3d) + 2, column=0, columnspan=2, pady=15
)

window.mainloop()