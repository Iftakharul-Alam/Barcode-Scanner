# Barcode Scanner — Python Project 007

A local desktop barcode and QR-code reader using Tkinter, OpenCV, ZXing-C++ and Pillow.

## Install

Requires Python 3.10+ and a graphical desktop.

```bash
python -m pip install -r requirements.txt
python barcode_scanner.py
```

On some Linux distributions install Tkinter separately (`sudo apt install python3-tk`). Camera permissions may be required on macOS and Windows.

## Features

- Webcam scanning, including bounding-box overlays
- Image upload and folder batch scanning
- Common 1D/2D formats supported by ZXing-C++
- Session history, duplicate suppression, clipboard copying
- CSV history export and latest-value TXT export
- Entirely local barcode processing

## Usage

Select a camera index (usually 0), click Start Camera, and hold a barcode clearly in view. Stop Camera releases the device. Scan Image accepts a single image. Batch Scan Folder processes image files in the selected folder (nonrecursive). Export CSV saves unique decoded values with timestamps and sources.

## Notes

The generated frontend illustration is a design concept, not a screenshot of the Tkinter implementation. This app scans barcodes; it does not generate them or look up products online. Duplicate history entries are suppressed per barcode value and format for the duration of the session. No history is saved automatically. For large batches, a busy main window may occur briefly when results are inserted. Webcam decoding runs on the GUI loop and performance depends on camera and machine speed.

## Privacy

All barcode data stays on your computer unless you explicitly export it or copy it to another application.
