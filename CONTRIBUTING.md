# Contributing

Contributions are welcome! Here's how to add a plugin:

1. **Ensure your repo has the `dsh-plugin` topic** on GitHub
2. **The plugin should declare a `dsh.bundle` manifest** (so it's installable via `dsh plugin add`)
3. **Find the right category** in `categories/` and add your plugin entry
4. **Submit a Pull Request**

## Format

Each plugin entry follows this format:

```
- [owner/repo](url) — Description of what the plugin does.
```

If the entry already exists in the wrong category, open an issue instead.

## Categories

| Category | File |
|----------|------|
| 🎨 UI Enhancements | `categories/ui-enhancements.md` |
| 🎭 Themes & Appearance | `categories/themes-appearance.md` |
| 💰 Usage & Billing | `categories/usage-billing.md` |
| 💬 Sessions & Messages | `categories/sessions-messages.md` |
| 🧠 Memory | `categories/memory.md` |
| 🔌 Models & Providers | `categories/models-providers.md` |
| 🧩 Skills | `categories/skills.md` |
| 🛠️ Tools & Capabilities | `categories/tools-capabilities.md` |
| 🔁 Workflow & Automation | `categories/workflow-automation.md` |
| 🔔 Notifications & Integrations | `categories/notifications-integrations.md` |
| 📱 Remote & Mobile | `categories/remote-mobile.md` |
| 🧑‍💻 Development & Runtime | `categories/development-runtime.md` |
| 🔒 Security & Privacy | `categories/security-privacy.md` |
| 🎮 Just for Fun | `categories/fun.md` |
| 📋 Awesome Lists & Collections | `categories/awesome-lists.md` |
| ⚠️ Weakly Related | `categories/weakly-related.md` |

## Shipping to the DSH plugin market index

If your plugin is published to npm and its `package.json` declares `dsh.bundle` (with a `patch` file path or list) and a `repository` field pointing back at your GitHub repo, the sync picks it up automatically and lists it in [index.json](https://billliao.github.io/awesome-dsh-plugin/index.json) (the DSH plugin market index source) — no PR needed.

- For `owner/dsh-foo`, the sync checks `dsh-foo` first. If it is missing or unrelated, the sync also checks `@owner/dsh-foo` (lowercase) in bounded batches. For this fallback, the repository's root `package.json` must declare that scoped name and a public DSH bundle. Discovery may take several syncs.
- Package must not be `private` and the listed version must not be deprecated
- GitHub repo still needs the `dsh-plugin` topic to appear in the category lists

## Not sure which category?

Open an issue and we'll help categorize it.
