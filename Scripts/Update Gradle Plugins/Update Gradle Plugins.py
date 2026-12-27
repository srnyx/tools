# Update Gradle plugins in all projects that use them

import json
import os
import re
from urllib.request import urlopen
from xml.etree import ElementTree

# Colors
HEADER = '\033[95m'
BLUE = '\033[94m'
GREEN = '\033[92m'
WARNING = '\033[93m'
RESET = '\033[0m'
BOLD = '\033[1m'

# Get config values
with open("config.json", "r") as file:
    config = json.load(file)
    parent_folder_path = config["parent_folder_path"]
    excluded_categories = config["excluded_categories"]
    versions = config.get("versions", {})

plugins = {
    "xyz.srnyx.gradle-galaxy": versions.get("gradle_galaxy"),
    "com.gradleup.shadow": versions.get("shadow"),
}
for plugin_id in config.get("extra_plugins", []):
    plugins.setdefault(plugin_id, versions.get(plugin_id))

# Match comments and raw strings first so examples inside them stay untouched.
plugin_pattern = re.compile(
    r'//[^\r\n]*|/\*.*?\*/|""".*?"""|'
    r'\bid\("([\w.-]+)"\)([ \t]+version[ \t]+)"(\d+\.\d+[\w.-]*(?:\+[\w.-]+)?)"',
    re.DOTALL,
)


def latest_version(plugin_id):
    path = plugin_id.replace(".", "/")
    url = f"https://plugins.gradle.org/m2/{path}/{plugin_id}.gradle.plugin/maven-metadata.xml"
    try:
        with urlopen(url, timeout=10) as response:
            version = ElementTree.parse(response).findtext("versioning/release", "").strip()
    except (OSError, ElementTree.ParseError) as error:
        raise SystemExit(f"Failed to fetch the latest version of {plugin_id}: {error}") from error

    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+-]*", version):
        raise SystemExit(f"No valid release found for {plugin_id}")
    return version


def update_plugin(match):
    plugin_id, spacing, version = match.groups()
    if plugin_id in ("com.github.johnrengelman.shadow", "io.github.goooler.shadow"):
        plugin_id = "com.gradleup.shadow"
    if plugin_id not in plugins or version.endswith("-SNAPSHOT"):
        return match.group()

    # Resolve each unpinned plugin once, only if a project uses it.
    if plugins[plugin_id] is None:
        plugins[plugin_id] = latest_version(plugin_id)
    return f'id("{plugin_id}"){spacing}"{plugins[plugin_id]}"'


# Iterate over all categories and projects
updates = {}
print(f"{HEADER}Starting to update Gradle plugins for all projects{RESET}")
with os.scandir(parent_folder_path) as categories:
    for category in categories:
        # Check if file is a directory
        if not category.is_dir():
            continue

        # Check if category is excluded
        if category.name in excluded_categories:
            print(f"{WARNING}{category.name}{RESET} Skipping category")
            continue

        print(f"{BLUE}{BOLD}{category.name}{RESET} Found category")
        category_path = f"{parent_folder_path}/{category.name}"
        with os.scandir(category_path) as projects:
            for project in projects:
                # Check if file is a directory
                if not project.is_dir():
                    continue

                log_name = f"{category.name}/{project.name}"
                print(f"{BLUE}{log_name}{RESET} Found project")

                # Check if build.gradle.kts file exists
                file_path = f"{category_path}/{project.name}/build.gradle.kts"
                if not os.path.exists(file_path):
                    continue
                print(f"{BLUE}{log_name}{RESET} Found build.gradle.kts")

                # Read
                with open(file_path, "r", encoding="utf-8", newline="") as file:
                    content = file.read()

                updated = plugin_pattern.sub(update_plugin, content)
                if updated != content:
                    updates[file_path] = updated

# Wait until all version lookups succeed before changing any files.
for file_path, content in updates.items():
    with open(file_path, "w", encoding="utf-8", newline="") as file:
        file.write(content)
    print(f"{GREEN}{file_path}{RESET} Successfully updated Gradle plugins")

print(f"{HEADER}Finished updating Gradle plugins for all projects{RESET}")
