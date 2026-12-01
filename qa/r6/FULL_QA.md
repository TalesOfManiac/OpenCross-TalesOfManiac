# RC5 complete Windows QA

This branch contains only the TalesOfManiac installer and test source code. The three binary chunks are a lossless XZ encoding of four UTF-8 PowerShell files. `unpack_full_qa.py` verifies their exact original SHA-256 values before running tests. All fixture data is created in disposable temporary directories. The scripts do not install to a real game or publish a release. The test executable is a synthetic PE with version metadata, not OpenCross. No retail assets, original game executables or translation data are included.
