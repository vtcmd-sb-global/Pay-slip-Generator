PAYSLIP GENERATOR – APTECH Gulshan Campus
=============================================

1. RUN FROM SOURCE (developers)
   - Open a terminal in this folder
   - pip install -r requirements.txt
   - python payslip_ui.py

2. BUILD WINDOWS APP
   - On a Windows machine with Python 3.10+
   - Double-click  build_payslip.bat
   - Result:
       dist\PayslipGenerator\PayslipGenerator.exe   (portable)
       installer_output\PayslipGenerator_Setup_1.0.0.exe  (if Inno Setup installed)

3. USAGE
   - Enter Employee Name and Month & Year (required)
   - Enter Basic Salary – House Rent & Medical calculate automatically
   - Fill other earnings / deductions / leaves as needed
   - Click “Generate Payslip PDF”
   - PDFs are saved in the Output folder next to the application

Formulas match the original HTML Payslip App.
