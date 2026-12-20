# Security policy

meowTeX runs LaTeX, Python scripts and command-line tools on the files
people give it, often through an AI assistant. Please report any way to
make it do something the person did not ask for. Examples:

- running shell commands or writing files outside the document folder;
- leaking a document's content to a network service;
- getting a script to follow instructions hidden in a PDF, a `.bib` file
  or a template.

## How to report

Use GitHub's private vulnerability reporting: go to the **Security** tab of
the repository and choose **Report a vulnerability**. Do not open a public
issue or pull request.

Include the steps, the files and the commands to reproduce it. You will get
an answer within 14 days. A fix is credited to you unless you prefer
otherwise.

## Supported versions

Only the latest release and the `main` branch receive fixes.
