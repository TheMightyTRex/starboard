### Security
- **Release gate security scan (DASH-833):** the Subsonic sign-in marks its MD5 as not for security, as that API requires. Two test keys that looked real are now plainly made up, and the made-up test keys are listed for the secret scan. The image takes Alpine's fixed busybox (1.38.0-r13) and krb5-libs (1.22.5-r0) when it is built without a cache.
