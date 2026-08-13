# Payslip Generator – APTECH Gulshan Campus

Professional desktop application for salary calculation and payslip generation.

## Features

- **Live calculation** – House Rent & Medical Allowance auto-calculated from Basic × percentage; Gross / Deductions / Net update instantly
- **Full validation** – required fields, non-negative amounts, percentage range 0–100, leave logic (availed ≤ total)
- **Professional PDF** – A4 payslip matching the original design, with company letterhead, earnings, deductions, leaves and net salary
- **Editable company header** – change name/address once; it appears on every payslip
- **Safe output** – PDFs go to an `Output` folder; existing files are never overwritten (numeric suffix added)
- **Windows desktop app** – standalone `.exe` + optional professional installer with Start Menu / Desktop shortcuts and uninstaller

## Quick Start (developers)

```bash
pip install -r requirements.txt
python payslip_ui.py          # Launch the GUI
```

## Calculation formulas (same as the original HTML app)

| Field              | Formula                                      |
|--------------------|----------------------------------------------|
| House Rent         | `round(Basic × HRA% / 100)`                  |
| Medical Allowance  | `round(Basic × Medical% / 100)`              |
| Gross Income       | Basic + HRA + Conveyance + Medical + Other + Arrears |
| Total Deduction    | PF + ESI + Loan + Income Tax + Other/Late    |
| Net Salary         | Gross − Total Deduction                      |
| Leave Balance      | Total − Availed                              |

Defaults: HRA 45 %, Medical 10 % (editable).

## Building the Windows Application

### Prerequisites

1. **Windows 10/11** machine  
2. **Python 3.10+** (https://www.python.org/downloads/) – tick “Add to PATH”  
3. **Inno Setup 6** (optional, for the installer) – https://jrsoftware.org/isinfo.php  

### One-click build

```bat
build_payslip.bat
```

This will:

1. Create a virtual environment  
2. Install dependencies  
3. Generate the application icon (if missing)  
4. Build a standalone folder with PyInstaller → `dist\PayslipGenerator\`  
5. (If Inno Setup is installed) compile a professional installer → `installer_output\PayslipGenerator_Setup_1.0.0.exe`  

### Manual steps

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python create_icon.py
pyinstaller --noconfirm PayslipGenerator.spec
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
```

### Distributing

| Artefact | Audience |
|----------|----------|
| `installer_output\PayslipGenerator_Setup_1.0.0.exe` | End users – double-click to install |
| `dist\PayslipGenerator\` folder | Portable use / IT deployment (no install needed) |

After installation the user finds:

- Start Menu → **Payslip Generator**
- Optional Desktop shortcut
- Uninstaller via Windows Settings → Apps

## Project layout

```
PayslipGenerator/
├── payslip_ui.py              # Desktop GUI (tkinter)
├── payslip_core.py            # Calculation + PDF generation (reportlab)
├── requirements.txt
├── PayslipGenerator.spec      # PyInstaller spec
├── installer.iss              # Inno Setup script
├── build_payslip.bat          # One-click Windows build
├── create_icon.py             # Generates app_icon.ico
├── app_icon.ico               # Application icon (generated)
├── README.md
└── Output/                    # Generated PDFs (created at runtime)
```

## How to use the application

1. Fill **Employee Information** (Name and Month & Year are required).  
2. Enter **Basic Salary** and adjust HRA / Medical percentages if needed.  
3. Add other earnings and deductions.  
4. Optionally fill leave counts.  
5. Watch the **Live Summary** update automatically.  
6. Click **Generate Payslip PDF**.  
7. Open the PDF from the confirmation dialog or from the `Output` folder.

## License

Internal use – Aptech Computer Education / AGLSM Sdn BHD.
