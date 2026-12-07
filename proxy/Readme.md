Build the TLS reverse proxy (place `client.crt` and `client.key` in `proxy/ssl/` first; that folder is git-ignored):

```bash
docker build --build-arg DOMAIN=your_domain.com --build-arg PROXY_PASS=http://backend-host:9090 -t nginx-ssl .
```

The private key is copied into the image, so treat the image as a secret: do not push it to a public registry.
