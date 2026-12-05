# Extra CA certificates (optional)

Only needed on networks with a TLS-inspecting proxy, which is common on company laptops.
The symptom is AI summaries failing with:

```
ConnectError: [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: self-signed certificate in certificate chain
```

Put your network's root certificate here as a `.pem`, `.crt` or `.cer` (Base64/PEM) file, then
restart with `docker compose up -d`. LinkLens trusts it **in addition to** the normal public root
certificates; verification stays on.

Certificate files in this folder are git-ignored. They aren't secret, but they're specific to
your network.

## Export it on Windows (PowerShell)

This connects to a public site, asks Windows which root certificate it trusts for that
connection, and saves that root here:

```powershell
$hostName = "martinfowler.com"
$tcp = New-Object Net.Sockets.TcpClient($hostName, 443)
$ssl = New-Object Net.Security.SslStream($tcp.GetStream())
$ssl.AuthenticateAsClient($hostName)
$chain = New-Object Security.Cryptography.X509Certificates.X509Chain
[void]$chain.Build((New-Object Security.Cryptography.X509Certificates.X509Certificate2($ssl.RemoteCertificate)))
$root = $chain.ChainElements[$chain.ChainElements.Count - 1].Certificate
$tcp.Close()
"Root certificate: " + $root.Subject
"-----BEGIN CERTIFICATE-----`n" + [Convert]::ToBase64String($root.RawData, 'InsertLineBreaks') + "`n-----END CERTIFICATE-----" |
  Set-Content -Encoding ascii .\certs\network-root-ca.pem
```

If the printed subject is a well-known public authority (for example DigiCert or ISRG), your
network isn't intercepting TLS and you don't need this file.
