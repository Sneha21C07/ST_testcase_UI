---
name: compare-code-files
description: "Compare two code files or code modules, identify discrepancies, and generate a structured remediation report."
input-parameters:
  - name: base_file
    description: "Path to the canonical or reference implementation"
    required: true
  - name: target_file
    description: "Path to the file or implementation under review"
    required: true
  - name: language
    description: "Optional: language or technology type (C#, Java, Python, JavaScript, SQL, XML, etc.)"
    required: false
  - name: focus_areas
    description: "Optional: specific modules, methods, APIs, or business rules to focus on"
    required: false
  - name: report_format
    description: "Optional: executive, technical, detailed, or all"
    required: false
---

# Code Comparison Prompt

Compare the base and target code files in detail and generate a review-ready code comparison report.

## What to analyze

- Structural differences
- Missing or extra classes, methods, properties, functions, or modules
- Logic mismatches and behavioral differences
- Dependency and framework differences
- Data flow and parameter/output differences
- Naming and standards differences
- Risk and remediation priorities

## How to use

### Basic comparison
```
/compare-code-files
base_file: src/BaseService.cs
target_file: src/TargetService.cs
```

### Focused review
```
/compare-code-files
base_file: src/BaseController.java
target_file: src/TargetController.java
language: Java
focus_areas: validation, error handling, API contracts
report_format: detailed
```

### Cross-language comparison
```
/compare-code-files
base_file: app/base.py
target_file: app/target.py
language: Python
report_format: executive
```

## Expected output

Provide:

- Technology identified
- Comparison mode
- Executive summary
- Structured findings with severity and impact
- Missing and additional components
- Remediation recommendations
- Similarity matrix
- Final conclusion

## Reporting standards

- Mark each discrepancy by severity: Critical, High, Medium, Low
- Note functional impact and risk
- Show the relevant code snippets or logic blocks from both files
- Recommend a specific fix when possible
- Calculate a practical overall similarity percentage

## Common scenarios

- Compare new implementation against a known-good baseline
- Validate refactoring for behavior preservation
- Check API parity between versions
- Review a migration or legacy modernization effort
- Confirm alignment with coding standards and architecture

## Success criteria

A strong comparison report should clearly answer:
- what changed
- why it matters
- how risky it is
- what should be fixed next
