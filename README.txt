SIGNDESK - Batch PDF Signing
============================

START
1. Extract this folder to a normal folder on your Windows PC.
2. Double-click Run_SignDesk.bat.
3. The first launch asks you to create an app password (8+ characters).
4. Later launches require that password.

WORKFLOW
1. Add the PDF files for one batch.
2. Choose an authorised transparent PNG signature.
3. Choose a separate output folder.
4. Drag on the PDF preview to place the signature. Adjust Signature size.
5. Click "Confirm & lock placement".
6. Click "Sign all PDFs". Originals are not overwritten; output names end in _signed.pdf.
7. Use "Lock app" to lock the workspace. Use "Change password" to change the password after entering the current one.

IMPORTANT LIMITATIONS / SAFEGUARDS
- This inserts a visible PNG image into PDFs. It is NOT a cryptographic PDF digital signature, certificate-based approval, or proof of identity.
- Only apply a signature when the signatory has explicitly authorised its use and the placement has been approved.
- The confirmed placement is locked for the current batch. It uses proportional page coordinates; PDFs with materially different layouts or page sizes should be split into separate batches and checked.
- This starter build places the signature on the same page number in each PDF as the preview document. It currently previews page 1.
- Review every output PDF before distributing it. Some PDFs may have different layouts, page sizes, rotations, or existing signature fields.
- Password protection gates access to the app UI. It does not encrypt the PDFs or the signature PNG on disk. Protect the Windows account and folders too.
- Password hash uses PBKDF2-HMAC-SHA256 with a per-install random salt.

DATA
App password and placement profile are stored in:
%APPDATA%\SignDesk

REQUIREMENTS
Windows 10/11, Python 3.11+, internet on first launch for installing PyMuPDF and Pillow.


OUTPUT FILE NAMING (UPDATED)
----------------------------
The output filename keeps each input PDF's original base name, then adds:
  - optional custom text entered in the app (for example: psd)
  - batch date in DDMMYY format
  - batch time in HHMM 24-hour format

Example:
  Input:  DGSPL_Darshan Salary Slip March.pdf
  Tag:    psd
  Output: DGSPL_Darshan Salary Slip March-psd-221226-1122.pdf

The date and time are generated once when you start the batch, so every PDF
in the same batch receives the same timestamp. The text field can be left blank.


VERSION 1.2 PLACEMENT CONTROLS
- Drag the signature on the preview or set X from left and Y from top as percentages.
- Adjust signature width with the size slider.
- The current PC local date and time are previewed and printed directly below the signature
  in DD-MM-YYYY and 24-hour HH:MM format.
- Confirm & lock freezes placement and size for the batch.
