# Stall IDE (Python Edition)

A beautifully crafted IDE dedicated to Python programming, explicitly designed for Windows.

## Features
- **Code Editor**: Robust code editing capabilities powered by QScintilla with syntax highlighting for Python.
- **In-Built Terminal**: Integrated command prompt / shell access for running your commands without leaving the editor.
- **Pip Manager**: A visual UI to list, install, and uninstall pip packages seamlessly without any lagging or thread blocking.
- **Icons**: Employs FontAwesome icons via `qtawesome` to give a professional and sleek appearance.
- **Windows Integration**: Utilizes `pywin32` for Windows-specific enhancements, fulfilling native expectations.
- **Zero Lagging**: Features like terminal processing and package management are properly threaded and run in the background.

## Requirements
Designed to be run on Windows. Make sure you have Python 3.7+ installed.

## Installation

Install the required packages using the following command:

```bash
pip install -r requirements.txt
```

## Running the IDE

Simply execute the main script:

```bash
python run.py
```
