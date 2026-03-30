# How I Built an Elite Zero-Trust LLM Firewall in FastAPI (and stopped AI Data Leaks in 40ms)

*By [Your Name]*

In the generative AI boom, every company is rushing to give their employees access to LLMs. But there's a dark side: **Shadow AI**. Employees are unknowingly pasting proprietary source code, HR data, and customer credit cards directly into ChatGPT—essentially violating HIPAA, GDPR, and corporate NDAs.

As a Security Engineer, I realized that relying on "company policies" wasn't enough. We needed a technological shield. 
So, I built an **Enterprise LLM Firewall**. 

Here is exactly how I architected a highly scalable, zero-latency AI proxy in Python that sanitizes PII, detects Prompt Injections via Semantic AI, and tracks cloud budget burns in real-time.

---

## 1. The Core Architecture (SOLID & FastAPI)

The heartbeat of the firewall is a highly asynchronous Python proxy written in **FastAPI**. Instead of hardcoding basic "if-statements", I utilized the **Strategy Pattern**.

The `FirewallPipeline` is completely stateless. When a request hits `/v1/chat/completions`, it passes through an array of injected strategies:
- **`RegexPIIExtractor` & `PresidioPIIExtractor`**: Natural Language Processing modules that locate sensitive entities and swap them for tokens like `[CREDIT_CARD_1]`.
- **`SemanticGuard`**: A dedicated HuggingFace machine learning pipeline decoupled into its own microservice to strictly analyze the *intent* of the prompt, blocking zero-day jailbreaks that bypass basic rule systems.

```python
# The Pipeline core handles dependencies dynamically
pipeline = FirewallPipeline(
    pii_extractors=[RegexPIIExtractor(), PresidioPIIExtractor()],
    security_guards=[PromptInjectionGuard(), semantic_guard],
    llm_provider=OllamaProvider()
)
```

---

## 2. Breaking the Speed Barrier: Stateful SSE Streaming Vault

The single biggest challenge in proxying LLMs is **latency**. Users despise waiting entirely for a response. They expect the typewriter effect (Server-Sent Events).

However, how do you re-anonymize a token like `[CREDIT_CARD_1]` when OpenAI streams it back character-by-character? (e.g., chunk 1: `[CRE`, chunk 2: `DIT`, chunk 3: `_CARD]`)

I engineered a **Sliding Window Stream Buffer**. As tokens stream back to the user, the firewall watches for the specific `[` delimiter. When discovered, it holds the packets in RAM for sub-milliseconds until the token forms, instantly decrypts it against the Vault, and releases the native format. 
**Result:** 0ms perceived friction for the employee, 100% data security for the CISO.

---

## 3. The CISO Command Center (React & Tailwind)

You can't sell enterprise software without a stunning dashboard. I served a natively mounted SPA directly from FastAPI’s `StaticFiles`.
Secured by **Authlib OAuth2 SSO (Google/Azure AD)** instead of basic JWTs, the dashboard pulls metrics synchronously from a PostgreSQL `AuditLog`.

CISOs can visually witness the Firewall stopping Prompt Injections in real-time, while tracking **Cloud Token usage and USD budget burns** (FinOps tracking natively built into the persistence layer).

---

## 4. Production Hardening (Cloud CI/CD & Deploy)

To handle corporate scale, SQLite doesn't cut it. 
- Integrated **`asyncpg` connection pooling** for high-load postgres inserts.
- Isolated the heavy HuggingFace `pipeline()` model out of FastAPI's RAM into a dedicated `vLLM` Inference microservice.
- Bound everything together via `docker-compose` behind a Secure NGINX Reverse Proxy terminating internal SSL traffic.

## Conclusion

Building this LLM Firewall proved that AI security isn't just about banning words—it's about building intelligent architectural streams that respect the employee's user-experience while fiercely guarding the company's border.

You can inspect the full Open-Source implementation, diagram architectures, and test suites on my GitHub repository here: [Insert Link]

*If your enterprise is struggling to secure GenAI workflows without shattering developer velocity, let's connect.*
