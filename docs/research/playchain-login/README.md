# PlayChain login persistence

Question: Why can Firebase Auth fail to restore a saved login when PlayChain reports a successful query?

Conclusion: Both unmodified baselines return a dictionary for Firebase Auth 11.14.0’s numeric limit `2`. The patched 4.0 prerelease dependency returned arrays and passed cross-process persistence checks. Existing duplicates remain visible to the SDK.

- [2026-12-19 source comparison](2026-12-19-source-comparison.md)
- [2026-12-19 isolated verification](2026-12-19-isolated-verification.md)
