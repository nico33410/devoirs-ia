# Project Instructions

## PowerShell Quality
- **PSScriptAnalyzer** is configured for PowerShell script linting/analysis
- Run it before committing PowerShell files (`.ps1`, `.psm1`, `.psd1`)
- Command: `Invoke-ScriptAnalyzer -Path <file-or-folder> -Severity Error,Warning`

## Language-Specific Skills
- **Always use available language-specific skills** for the language you're working with (e.g., `dotnet-webapi` for ASP.NET Core, `winforms-expert` for WinForms, `human-readable-code` for general code quality)
- **If no relevant skill exists**: ask the user to install one, and suggest the skill that would provide the highest code quality for that language/domain
- Prefer skills that enforce: readability, maintainability, performance awareness, SOLID principles, appropriate design patterns

## Notes
- Added by user on 2026-12-19
- Applies to all PowerShell scripts in this workspace
- Language-skill policy added 2026-12-19