# Update Gradle Plugins

A script to update some Gradle plugins (Gradle Galaxy, Shadow, etc...) for all my projects

## Usage

This is intended to be used with a folder structure like this:
```plaintext
Parent Folder
├───Category 1
│   ├───Project 1
│   │   └───build.gradle.kts
│   └───Project 2
│       └───build.gradle.kts
└───Category 2
    └───Project 3
        └───build.gradle.kts
```

Create `config.json` next to the script and run `python "Update Gradle Plugins.py"` from that directory.
By default the script looks up the latest releases of Gradle Galaxy and Shadow on the [Gradle Plugin Portal](https://plugins.gradle.org/).

```json
{
  "parent_folder_path": "../../../..",

  "excluded_categories": [
    "Minecraft Modpacks",
    "Web Extensions",
    "Websites"
  ]
}
```

### Choosing versions

Add a `versions` object to pin either or both plugins. The keys are `gradle_galaxy` and `shadow`.
You can also list other plugin IDs in `extra_plugins` and pin them by their full ID.
For example, this configuration updates Gradle Galaxy automatically and pins Shadow and Kotlin.

```json
{
  "parent_folder_path": "../../../..",
  "excluded_categories": [],
  "extra_plugins": ["org.jetbrains.kotlin.jvm"],
  "versions": {
    "shadow": "8.3.2",
    "org.jetbrains.kotlin.jvm": "2.1.0"
  }
}
```

The script updates literal versions such as `id("com.gradleup.shadow") version "8.3.2"` in `build.gradle.kts`.
It queries the portal once per unpinned plugin it finds and uses the `release` field from the plugin's Maven metadata.
Pin all plugins you use to run offline. If a lookup fails, the script exits before writing any files.
