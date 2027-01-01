# Security policy

Hemotype is pre-alpha software (0.1.0) on Blood 0.0.28, a pre-alpha language. Read this before you expose it to
anything you care about.

## Known weak points

- **Crypto and TLS are unaudited.** TLS, hashing and random numbers come from Blood packages that nobody has audited.
  The framework's own JWT, session, HTTP Digest and OAuth2/OIDC bearer code in `pkg/auth` is unaudited too. Do not
  use it to protect real data without your own review. Terminate TLS in a reverse proxy such as nginx
  ([deployment recipe](docs/guide/recipes/deployment.md)).
- **A trap in a handler exits the process** (status 101); it does not answer 500. Run under a supervisor.
- **Rate limits and jobs live in process memory** and are lost on restart. Without a peer address, anonymous clients
  share one rate-limit bucket unless you trust proxy headers.
- The full list is in the README under [Honest limits](README.md#honest-limits).

## What is in scope

A report is in scope when it shows that Hemotype code in this repository, used as documented, does one of these:

- accepts a request it should refuse (an authentication, scope or deny-by-default bypass; a validation bypass);
- leaks data it should not (a secret, a token, another user's session);
- can be made to exhaust memory or stop serving with a small request (beyond what the documented limits allow);
- builds a wrong signature, token or cookie check in `pkg/auth`.

Out of scope: weaknesses in Blood itself or its packages (report those to the Blood project), problems that need an
attacker who already controls the host, and the documented limits above.

## How to report

Use GitHub's private vulnerability reporting: open the [Security tab of hemotype/hemotype](https://github.com/hemotype/hemotype/security)
and choose **Report a vulnerability**. If you cannot use GitHub, write to hemotype@proton.me. Please do not open a public issue for a vulnerability. Include the version, a
minimal reproduction and what you expected. Do not send real secrets.

No response time is promised. The project is pre-alpha and maintained by one person; reports are read, but fixes may
take a while.
