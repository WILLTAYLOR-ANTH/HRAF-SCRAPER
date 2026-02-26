# A Selenium-based eHRAF World Cultures Database Scraper

Web scraper for extracting data from HRAF (Human Relations Area Files) eHRAF World Cultures database.

## Requirements

- Python 3.13 or higher
- Chrome browser
- ChromeDriver (compatible with your Chrome version)

## Setup

1. Install dependencies:
```bash
pip install selenium
```

2. Ensure ChromeDriver is installed and in your PATH, or use a version-compatible setup.

## Usage

Run the scraper:
```bash
python main.py
```

The scraper will navigate through search results and save data to `example.csv`.

## Configuration

Edit the following variables in `main.py`:
- `URL` - eHRAF database query URL
- `OUTPUT_FILE` - Output CSV filename
- `WAIT` - Maximum wait time for page elements (seconds)
