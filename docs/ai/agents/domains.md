# The domains Agent

Answers questions about a domain or one of its names: its IP addresses, mail
servers, name servers, TXT records, mail protection, who registered it and
when it expires, and its subdomains. It only uses the tools the request
needs: the IP of a name is one DNS lookup, without crt.sh.

| | |
| --- | --- |
| Target | A domain or one of its names, such as `example.com` or `www.example.com`. `españa.es` is looked up, and shown, as `xn--espaa-rta.es` |
| Tools | [crtsh](../../tools/domains/crtsh.md), [subfinder](../../tools/domains/subfinder.md), [dns](../../tools/domains/dns.md), [whois](../../tools/domains/whois.md) |
| Model | `qwen3.5:2b` by default, in `[agents.domains]` of `ai.toml` |


## How It Works

A typical search for the IP addresses of the subdomains of a domain goes
like this:

1. It runs `crtsh` on the domain and gets its subdomains from the public
   record of certificates, or `subfinder`, which asks many sources at once,
   crt.sh among them. When one fails or finds few names, it can run the
   other.
2. It marks the subdomains that matter for the request as leads.
3. It runs `dns` on the domain and on those leads, with the record types it
   needs: `A` and `AAAA` for addresses, `MX` for mail, `TXT` for services,
   `DMARC` for forged mail, `CAA` for certificates.
4. If the DNS records point to other names, such as a mail server, it may
   follow them too.

Some tool must run on the target before the agent ends. Which ones is for the
model to choose: not every request needs all of them.


## Requests It Fits

- "the test servers of example.com and their IP addresses"
- "the mail servers of example.com"
- "which services does example.com use, from its TXT records"
- "can someone send mail as example.com"
- "all the subdomains of example.com"
- "who registered example.com and when does it expire"


## Limits

- It only knows what is public: certificates and DNS.
- crt.sh only has the names that appear in certificates. A subdomain without
  its own certificate, or under a wildcard one, does not appear. subfinder
  also looks in archives of the web and records of DNS, but only in the
  sources that need no key.
- Without subfinder installed, the agent only has crt.sh for subdomains.
- With the default `max_leads` of 25, a domain with many subdomains is only
  partly looked up in DNS. Raise it in `ai.toml` if you need more.


## Related Pages

- [Agents](README.md)
- [crt.sh](../../tools/domains/crtsh.md)
- [subfinder](../../tools/domains/subfinder.md)
- [DNS](../../tools/domains/dns.md)
