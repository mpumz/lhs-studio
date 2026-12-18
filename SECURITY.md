# Security policy

LHS Studio is a local research prototype. It is not a hardened multi-user service.

## Reporting

Do not post credentials, exploit details or private experiment data in public issues. Report suspected vulnerabilities privately to the repository owner through GitHub's private vulnerability reporting.

## Safe operation

- Keep the service bound to 127.0.0.1.
- Use isolated containers for generated commands.
- Do not mount the home directory or credential stores into a model container.
- Never place secrets in prompts, task fixtures or trace files.
- Review exported archives before sharing.
