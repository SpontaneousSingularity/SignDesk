SIGNDESK - CREATE A SHAREABLE WINDOWS INSTALLER
================================================

This is a Windows build kit. It creates:
  dist\SignDesk.exe
  installer\SignDesk_Setup_1.2.0.exe

BUILD STEPS (must be run on Windows 10/11):
1. Extract the entire ZIP to a local folder, e.g. Desktop\SignDesk_Setup_Builder.
2. Install Python 3.11 or newer from https://www.python.org/downloads/windows/
   During setup, enable "Add Python to PATH".
3. Install Inno Setup 6 from https://jrsoftware.org/isinfo.php
4. Double-click BUILD_WINDOWS.bat and wait for it to finish.
5. Send installer\SignDesk_Setup_1.2.0.exe to the recipient.
6. The recipient double-clicks the setup EXE and follows the installer.

The recipient does NOT need Python or Inno Setup. The build computer needs them.
The app's first launch asks the recipient to create their own app password.
The app stores password data in that Windows user's %APPDATA%\SignDesk folder.

IMPORTANT:
- Build the installer on a Windows PC. This package does not contain a prebuilt
  Windows EXE because a reliable Windows executable/installer must be built and
  tested in a Windows environment.
- The app inserts visible PNG signature images into PDFs. It is not a certificate-
  based cryptographic digital signature.
- Use only signatures authorised by their owners. Test with copies of sample PDFs,
  inspect every output, and ensure placement is correct before real use.
- SmartScreen may show an unknown-publisher warning because the installer is not
  code-signed. Do not bypass warnings unless you trust the build and source.
- The setup installs the app for all users (administrator permission may be asked).

UPDATED OUTPUT NAMING
The app now adds a DDMMYY date and HHMM 24-hour time to the end of each
output PDF name. An optional text field inserts a label such as "psd" between
the original filename and the date/time. Example:
DGSPL_Darshan Salary Slip March-psd-221226-1122.pdf


VERSION 1.2.0 - PLACEMENT AND DATE/TIME
- Drag the signature on the PDF preview, or enter X from left and Y from top as percentages.
- Adjust signature width using the size slider (5% to 60% of page width).
- Preview displays the current local date and time below the signature.
- Batch output PDFs print DD-MM-YYYY and 24-hour HH:MM below the signature.
- Confirm & lock freezes the position and size for the batch.
- If there is insufficient room below the signature, move it higher or reduce its size.
