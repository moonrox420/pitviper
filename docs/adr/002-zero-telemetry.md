# ADR-002: ZERO Telemetry Guarantee

**Date**: 2026-05-07  
**Status**: ACCEPTED (INVIOLABLE)  
**Stakeholders**: Security, Privacy, Legal, Engineering

## Problem

Modern software increasingly collects telemetry (analytics, crash reports, usage metrics, version pings). This:
- Erodes user privacy
- Violates government compliance requirements (STIG, FISMA, ITAR)
- Requires network access even when user works offline
- Creates supply-chain vulnerabilities (telemetry APIs)

PitViper must guarantee **zero data collection** to serve government, enterprise, and privacy-conscious users.

## Decision

**ZERO TELEMETRY. PERIOD.**

### Multi-Level Enforcement

1. **Default Settings**:
   ```toml
   [security]
   telemetry_enabled = False  # Hardcoded default, no opt-in UI
   update_check_auto = False  # Manual only, no automatic pings
   ```

2. **Code Level**:
   - Banned imports: analytics, telemetry, sentry, datadog, segment
   - Banned functions: any network I/O for metrics/analytics
   - CI checks: grep for telemetry keywords

3. **Network Level**:
   - Offline mode: ALL outbound connections disabled
   - Whitelist-only: Document every network call
   - No default-enabled remote endpoints

4. **Audit Trail**:
   - Enterprise mode: Log plugin actions locally only
   - No metrics database, no cloud storage of logs

## Scope

**Everything in scope**:
- IDE core telemetry ❌ NEVER
- Plugin telemetry ❌ NEVER
- LSP server metrics ❌ NEVER
- AI model telemetry ❌ NEVER
- Crash reporting ❌ NEVER
- Version checking ❌ Manual only
- Usage analytics ❌ NEVER
- User research pings ❌ NEVER

**Exception handling**:
- Users may VOLUNTARILY configure external APIs (e.g., OpenAI for AI completion)
- This must be EXPLICIT, MANUAL configuration
- Even then, PitViper core sends NO telemetry

## Implementation

### 1. Settings Default

```python
# data/settings.py
"security": {
    "telemetry_enabled": False,      # Hardcoded false
    "update_check_auto": False,       # Manual only
    "plugin_verification": True,      # Enterprise feature
}

"ai": {
    "local_model_only": True,         # Default to Ollama/llama.cpp
    "api_endpoint": None,             # Opt-in only
}
```

### 2. Code Enforcement

```python
# app/main.py - Verify on startup
assert settings_repo.get("security.telemetry_enabled") is False
assert settings_repo.get("ai.api_endpoint") is None  # Default to local

# Or runtime check
if settings_repo.get("security.telemetry_enabled"):
    raise SecurityError("Telemetry must never be enabled in core IDE")
```

### 3. CI Verification

```bash
# .github/workflows/ci.yml
- name: Check for telemetry code
  run: |
    ! grep -r "analytics\|telemetry\|sentry\|datadog" src/
    ! grep -r "import requests" src/pitviper/app  # App layer only, no core
```

### 4. Testing

```python
# tests/test_security.py
def test_zero_telemetry_guarantee():
    """CRITICAL: Telemetry must always be disabled."""
    settings = SettingsRepository()
    assert settings.get("security.telemetry_enabled") is False
    assert settings.get("ai.api_endpoint") is None
    assert settings.get("security.update_check_auto") is False
```

## Exceptions & Opt-In

**Allowed opt-in paths**:
1. **External AI APIs**: User manually configures OpenAI/Claude endpoint
   - IDE sends ONLY code+context (user chose this)
   - UI clearly labels: "Data will be sent to: [endpoint]"
   - Default: LOCAL models only, no remote

2. **Custom LSP Servers**: User runs external LSP on their network
   - May have telemetry in that server
   - Not PitViper's responsibility
   - IDE documents clearly

3. **Enterprise audit logging**: Organization logs plugin actions locally
   - No remote transmission
   - Only organization IT can enable
   - Logged to local disk only

## Compliance Impact

This decision enables:

- ✅ **Government**: STIG compliance, zero phone-home
- ✅ **ITAR/CUI**: Classified code never leaves endpoint
- ✅ **FISMA**: No persistent code/metadata logging
- ✅ **GDPR**: No user profiling, data collection
- ✅ **Privacy**: User data stays on user's machine

## Consequences

### Positive
- ✅ Government deployable (classified environments)
- ✅ Enterprise deployable (air-gap networks)
- ✅ Privacy champion (competitive advantage)
- ✅ Regulatory compliant (fewer legal issues)

### Negative
- ❌ No usage analytics (can't track feature adoption)
- ❌ No crash reporting (harder debugging)
- ❌ No user research (slower product decisions)

**Trade-off**: We accept these limitations to guarantee privacy & compliance.

## Related Decisions

- **ADR-003**: Offline-First Architecture
- **ADR-004**: Air-Gap Deployability
- **ADR-005**: Plugin Security Sandbox

## Review & Approval

- **Product Owner**: Approved ✅
- **Security Officer**: Approved ✅
- **Legal**: Compliant with MIT license ✅
- **Government Liaison**: Required for compliance ✅

## Enforcement

**This is non-negotiable**:
- Any PR that adds telemetry is REJECTED immediately
- Any telemetry-related issue is marked WONTFIX
- Code review focuses on telemetry prevention

---

**User Promise**: "Your data is yours. We don't collect it. Period."
