"""Render the interactive TonAPI review page and update its blacklist CSV."""

import csv
import html
import re
from pathlib import Path
from urllib.parse import urlsplit

from to_review.models import AssetData

TO_REVIEW_DIR = Path(__file__).resolve().parent

ROW_TEMPLATE = """
      <tr class="row{i}">
        <td class="index">{i}</td>
        <td class="address"><a href="{link}" class="address{i}">{address}</a></td>
        <td class="category"><input type="text" class="category{i}" name="category{i}" placeholder="Enter category" value="{category}"></td>
        <td class="name"><input type="text" class="name{i}" name="name{i}" placeholder="Enter name" value="{name}"></td>
        <td class="website website{i}">{website}</td>
        <td class="description"><input type="text" class="description{i}" name="description{i}" placeholder="Enter description" value="{description}"></td>
        <td class="accept"><input type="checkbox" class="accept{i}" name="{i}"></td>
      </tr>
"""

PAGE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>To review</title>
  <style>
    body {{
      font-family: Arial, sans-serif;
    }}
    a {{
        text-decoration: none;
    }}
    table {{
      border-collapse: collapse;
    }}
    th, td {{
      padding: 9px;
      text-align: left;
      border: 1px solid #ddd;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .address {{
      min-width: 260px;
      max-width: 280px;
    }}
    .name {{
      min-width: 190px;
      max-width: 210px;
    }}
    .category {{
      min-width: 170px;
      max-width: 190px;
    }}
    .website {{
      min-width: 150px;
      max-width: 200px;
    }}
    .description {{
      width: 100%;
    }}
    th {{
      background-color: #f4f4f4;
    }}
    tr:nth-child(even) {{
      background-color: #f9f9f9;
    }}
    input[type="text"] {{
      width: 100%;
      padding: 6px;
      box-sizing: border-box;
      font-size: 16px;
    }}
    button {{
      padding: 10px 15px;
      width: 100%;
      font-size: 14px;
      cursor: pointer;
      background-color: lightsteelblue;
      border-radius: 4px;
      border: none;
    }}
    button:hover {{
      background-color: lightblue;
    }}
    .index {{
        text-align: center;
    }}
    #floating-button {{
      max-width: 160px;
      position: fixed;
      top: 3px;
      right: 10px;
      background-color: #007BFF;
      color: white;
      border: none;
      border-radius: 4px;
      padding: 12px 20px;
      font-size: 16px;
      cursor: pointer;
      z-index: 1000;
    }}
    #floating-button:hover {{
      background-color: #0056b3;
    }}
  </style>
</head>
<body>
  <h2>To review</h2>
  <table>
    <thead>
      <tr>
        <th class="index">#</th>
        <th>Address</th>
        <th>Category</th>
        <th>Name</th>
        <th>Website</th>
        <th>Description</th>
        <th>Accept</th>
      </tr>
    </thead>
    <tbody>
      {rows}
    </tbody>
  </table>
  <button id="floating-button" onclick="handleGenerateButtonClick()">Generate YAMLs</button>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js"></script>
  <script>
      const yamlQuote = (value) => JSON.stringify(String(value == null ? "" : value));

      function handleGenerateButtonClick() {{
          const checkboxes = document.querySelectorAll('input[type="checkbox"]');
          if (checkboxes.length === 0) {{
              alert("No rows to export.");
              return;
          }}

          const acceptedGroups = new Map();
          const skippedAddresses = [];
          checkboxes.forEach((checkbox) => {{
              const idx = checkbox.name;
              const address = document.querySelector(`.address${{idx}}`).textContent.trim();
              if (checkbox.checked) {{
                  const name = document.querySelector(`.name${{idx}}`).value.trim() || "unnamed";
                  const website = document.querySelector(`.website${{idx}}`).textContent.trim();
                  const description = document.querySelector(`.description${{idx}}`).value.trim();
                  if (!acceptedGroups.has(name)) {{
                      acceptedGroups.set(name, []);
                  }}
                  acceptedGroups.get(name).push({{ address, name, website, description }});
                  document.querySelector(`.row${{idx}}`).style.backgroundColor = "lightgrey";
              }} else {{
                  skippedAddresses.push(address);
                  document.querySelector(`.row${{idx}}`).style.backgroundColor = "white";
              }}
          }});

          const zip = new JSZip();
          zip.file("skip_list.csv", skippedAddresses.join("\\n"));
          const usedFilenames = new Set(["skip_list.csv"]);
          for (const [name, entries] of acceptedGroups.entries()) {{
              const content = entries.map((item) => {{
                  const lines = [];
                  lines.push("- address: " + yamlQuote(item.address) + "\\n");
                  lines.push("  name: " + yamlQuote(item.name) + "\\n");
                  if (item.description !== "") {{
                    lines.push("  description: " + yamlQuote(item.description) + "\\n");
                  }}
                  if (item.website !== "") {{
                    lines.push("  websites:\\n    - " + yamlQuote(item.website) + "\\n");
                  }}
                  return lines.join("");
              }}).join("");

              const slug = name.toLowerCase()
                  .replace(/[^a-z0-9_-]+/g, "_")
                  .replace(/^_+|_+$/g, "") || "assets";
              let filename = `${{slug}}.yaml`;
              let suffix = 2;
              while (usedFilenames.has(filename)) {{
                  filename = `${{slug}}-${{suffix++}}.yaml`;
              }}
              usedFilenames.add(filename);
              zip.file(filename, content);
          }}

          zip.generateAsync({{ type: "blob" }}).then(function (blob) {{
              const url = URL.createObjectURL(blob);
              const a = document.createElement("a");
              a.href = url;
              a.download = "generated_yamls.zip";
              document.body.appendChild(a);
              a.click();
              document.body.removeChild(a);
              window.setTimeout(() => URL.revokeObjectURL(url), 1000);
          }});
      }}
  </script>
</body>
</html>
"""


def _website_markup(value: str) -> str:
    """Escape website metadata and link only to explicit HTTP(S) URLs."""
    website = str(value or "").strip()
    escaped_text = html.escape(website, quote=True)
    if not website:
        return ""

    candidate = website
    if candidate.startswith("//"):
        candidate = "https:" + candidate
    elif not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", candidate):
        candidate = "https://" + candidate

    try:
        parsed = urlsplit(candidate)
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
            return escaped_text
    except ValueError:
        return escaped_text

    href = html.escape(candidate, quote=True)
    return (
        f'<a href="{href}" target="_blank" rel="noopener noreferrer">'
        f"{escaped_text}</a>"
    )


def generate_to_review_html(assets: list[AssetData], output_path=TO_REVIEW_DIR / "to_review.html"):
    """Write a review page with HTML-escaped fields and safe website links."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, asset in enumerate(assets):
        rows.append(
            ROW_TEMPLATE.format(
                i=i,
                link=html.escape(str(asset.link), quote=True),
                address=html.escape(str(asset.address), quote=True),
                category=html.escape(str(asset.category), quote=True),
                name=html.escape(str(asset.name), quote=True),
                website=_website_markup(asset.website),
                description=html.escape(str(asset.description), quote=True),
            )
        )

    output_path.write_text(PAGE_TEMPLATE.format(rows="".join(rows)), encoding="utf-8")


def add_blacklist(assets: list[AssetData], blacklist_path=TO_REVIEW_DIR / "blacklist.csv"):
    """Persist a clean, ordered list of unique blacklist addresses."""
    blacklist_path = Path(blacklist_path)
    blacklist_path.parent.mkdir(parents=True, exist_ok=True)
    addresses = []
    existing = set()
    if blacklist_path.exists():
        with blacklist_path.open("r", encoding="utf-8", newline="") as source:
            for row in csv.reader(source):
                address = row[0].strip() if row else ""
                if address and address not in existing:
                    existing.add(address)
                    addresses.append(address)

    for asset in assets:
        address = str(asset.address).strip()
        if address and address not in existing:
            existing.add(address)
            addresses.append(address)

    with blacklist_path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerows([[address] for address in addresses])
