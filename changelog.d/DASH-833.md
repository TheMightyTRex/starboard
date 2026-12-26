### Security
- **Release gate security scan (DASH-833):** two test keys that looked real are now plainly made up. The secret scan now lists the made-up test keys. The image takes Alpine's fixed busybox (1.38.0-r13) and krb5-libs (1.22.5-r0) when it is built without a cache.
### Fixed
- **Reelix contract check (DASH-833):** the check now starts when Docker has no network ranges left. It no longer stops with "network bench-rxcat-net-front not found".
