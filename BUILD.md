# Building GeminiShop Executable

This guide explains how to build and distribute GeminiShop as a standalone executable.

## Prerequisites

1. **Python 3.8+** installed
2. **Virtual environment** (recommended)
3. All dependencies installed from `requirements.txt`

## Quick Build

The easiest way to build is using the provided build script:

```bash
# Windows
build.bat
```

This will:
1. Clean previous build artifacts
2. Install/update PyInstaller
3. Build the executable using the spec file
4. Create a distributable folder in `dist/GeminiShop/`

## Manual Build

If you prefer to build manually:

```bash
# 1. Install dependencies (if not already done)
pip install -r requirements.txt

# 2. Clean previous builds (optional)
rmdir /s /q build dist

# 3. Build with PyInstaller
pyinstaller GeminiShop.spec
```

## Build Output

After building, you'll find:
- **Executable**: `dist/GeminiShop/GeminiShop.exe`
- **Dependencies**: All required DLLs and libraries in `dist/GeminiShop/`

## Distribution

To distribute your application:

1. **Zip the entire folder**: `dist/GeminiShop/` → `GeminiShop.zip`
2. **Share the zip file** with users
3. Users extract and run `GeminiShop.exe`

### Important Notes for Users

The distributed application:
- **Does NOT include the Google API key** - users must set their own key via Settings
- **Requires credentials.json** for Google Sheets integration (optional feature)
- **Stores settings securely** in Windows Credential Manager via keyring

## Rebuilding After Updates

When you update the code:

1. **Make your changes** to the Python source files
2. **Test locally** by running `python main.py`
3. **Rebuild** by running `build.bat` again
4. **Redistribute** the new `dist/GeminiShop/` folder

The build script automatically:
- Cleans old build artifacts
- Rebuilds from scratch
- Creates a fresh distribution folder

## Customization

### Adding an Icon

1. Create or obtain an `.ico` file (e.g., `icon.ico`)
2. Place it in the project root
3. Edit `GeminiShop.spec` and change the icon line:
   ```python
   icon='icon.ico'
   ```
4. Rebuild

### Reducing Build Size

The spec file already excludes common unnecessary packages (matplotlib, numpy, pandas, etc.). To further reduce size:

1. Edit `GeminiShop.spec`
2. Add more packages to the `excludes` list
3. Rebuild

### Console Mode (for Debugging)

To see console output for debugging:

1. Edit `GeminiShop.spec`
2. Change `console=False` to `console=True`
3. Rebuild

The executable will now show a console window with debug output.

## Troubleshooting

### Build Fails with "Module not found"

- **Solution**: Add the missing module to `hiddenimports` in `GeminiShop.spec`

### Executable crashes on startup

- **Solution**: Build with `console=True` to see error messages
- Check that all data files are included in the `datas` list

### Missing DLL errors

- **Solution**: Ensure PyInstaller is up to date: `pip install --upgrade pyinstaller`

### Large file size

- **Solution**: Add unnecessary packages to the `excludes` list in the spec file

## Build Artifacts

The build process creates several folders:

- **`build/`**: Temporary build files (can be deleted)
- **`dist/GeminiShop/`**: Final distributable folder (keep this)
- **`__pycache__/`**: Python cache files (can be deleted)

The build script automatically cleans `build/` and `dist/GeminiShop/` before each build.

## Development vs Production

### Development (running from source):
```bash
python main.py
```
- Faster iteration
- Easier debugging
- Requires Python and dependencies installed

### Production (built executable):
```bash
dist/GeminiShop/GeminiShop.exe
```
- No Python installation required
- Standalone distribution
- Larger file size but easier for end users

## Version Management

When releasing updates:

1. Update version info in your code (consider adding a `__version__` variable)
2. Rebuild the executable
3. Rename the distribution folder to include version: `GeminiShop-v1.0.0/`
4. Zip and distribute

## Additional Resources

- [PyInstaller Documentation](https://pyinstaller.org/)
- [PyQt6 Documentation](https://www.riverbankcomputing.com/static/Docs/PyQt6/)
- [Google AI Studio](https://aistudio.google.com/app/apikey) - Get API key
