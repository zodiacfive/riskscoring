# Security

## Security Layers

```
Code commit
    │
    ├── Pre-commit hooks        (ruff lint, format, debug-statement check)
    │
    ├── GitHub Actions CI
    │     ├── Bandit            (Python SAST)
    │     ├── pip-audit         (dependency CVE check)
    │     └── Checkov           (Terraform misconfiguration)
    │
    ├── Dependabot              (weekly pip + GitHub Actions updates)
    │
    └── Runtime
          ├── Azure Key Vault   (no secrets in code or env files)
          └── Model integrity   (models loaded only from trusted Azure Blob)
```

---

## Tools Reference

### SAST — Static Application Security Testing

| Tool | What it catches | When it runs |
|---|---|---|
| **Bandit** | Hardcoded secrets, `pickle.loads()`, `subprocess` injection, insecure crypto | CI on every push |
| **Semgrep** | ML-specific patterns, injection, insecure deserialization | CI on every push |
| **Checkmarx / Veracode** | Enterprise SAST — deep Python analysis (used in large orgs) | On-demand / nightly |

### Dependency Scanning

| Tool | What it catches | When it runs |
|---|---|---|
| **Dependabot** | Known CVEs in `requirements.txt`, outdated GitHub Actions | Weekly (Monday) |
| **pip-audit** | PyPI advisory database — transitive vulnerabilities | CI on every push |
| **Snyk** | Deeper transitive dependency graph analysis | CI / nightly |

### Container Scanning

| Tool | What it catches | When it runs |
|---|---|---|
| **Trivy** | CVEs in Docker base image and installed packages | CI before push to ACR |

### IaC Scanning

| Tool | What it catches | When it runs |
|---|---|---|
| **Checkov** | Open storage containers, unencrypted resources, missing Key Vault refs | CI on every push |
| **tfsec** | Terraform-specific security misconfigurations | CI on every push |

### GenAI / LLM Specific

| Tool | What it catches | When it runs |
|---|---|---|
| **Microsoft PyRIT** | Prompt injection, jailbreaks, data leakage via LLM responses | Manual / red-team sprints |
| **Garak** | LLM vulnerability scanning — tests API endpoints for model manipulation | Manual / pre-release |

---

## ML-Specific Risks

| Risk | Description | Mitigation |
|---|---|---|
| **Model deserialization** | `pickle.load()` on untrusted files allows arbitrary code execution | Models loaded only from trusted Azure Blob; Bandit flags all pickle usage |
| **Adversarial inputs** | Crafted inputs manipulate XGBoost prediction | Input validation via Pydantic `Field` constraints at API boundary |
| **Model poisoning** | Malicious training data skews predictions | Training data sourced only from verified Kaggle dataset; hash-checked |
| **Score manipulation** | Attacker reverse-engineers scoring to craft low-risk profiles | `/model/info` exposes no feature weights; model weights never returned |
| **GPT-4o prompt injection** | Malicious company name manipulates recommendation output | Company name used only in prompt context, not as instructions |

---

## Secrets Management

- All secrets stored in **Azure Key Vault**
- Container App reads secrets from Key Vault at runtime
- No secrets in Docker image, environment variables in plain text, or git
- `.env` is in `.gitignore` — `.env.example` has placeholder values only

## Adding to CI Pipeline

Add to `.github/workflows/deploy.yml`:

```yaml
- name: Bandit SAST
  run: |
    pip install bandit
    bandit -r app/ -ll -x tests/

- name: pip-audit dependency scan
  run: |
    pip install pip-audit
    pip-audit -r requirements.txt

- name: Trivy container scan
  uses: aquasecurity/trivy-action@master
  with:
    image-ref: ${{ env.ACR_NAME }}.azurecr.io/${{ env.IMAGE_NAME }}:${{ steps.meta.outputs.sha_tag }}
    format: table
    exit-code: 1
    severity: CRITICAL,HIGH

- name: Checkov IaC scan
  run: |
    pip install checkov
    checkov -d terraform/ --quiet --framework terraform
```

## Interview Notes

**Q: Why is `pickle` dangerous for ML models?**
`pickle.load()` executes arbitrary Python code during deserialization. A malicious model file can run any command on the server. Mitigations: load models only from trusted Azure Blob with access controls; Bandit flags every `pickle.loads()` call; consider safer formats like ONNX or joblib with integrity checks.

**Q: How would you prevent score manipulation?**
The `/model/info` endpoint exposes accuracy and AUC but never feature weights or decision thresholds. Pydantic validates all inputs at the boundary — out-of-range values are rejected before reaching the model. Rate limiting on the `/score` endpoint prevents bulk probing to reverse-engineer the model.

**Q: What is the difference between Dependabot and Snyk?**
Dependabot catches direct dependency CVEs from the GitHub Advisory Database. Snyk builds a full dependency graph including transitive dependencies and catches vulnerabilities Dependabot misses. Snyk also monitors continuously, not just weekly.

**Q: What does Checkov check in Terraform?**
Misconfigurations like: storage containers with public access, resources without encryption at rest, Key Vault soft-delete disabled, no diagnostic logging, overly permissive IAM roles. Maps findings to CIS benchmarks and compliance frameworks (SOC2, PCI-DSS).

**Q: How would you secure the model in production?**
Store model in Azure Blob with private access + managed identity. Hash-verify the model file on load (SHA256 checksum stored separately in Key Vault). Use ONNX format instead of pickle to eliminate deserialization risk. Rotate model versions via Azure ML model registry with full audit trail.
