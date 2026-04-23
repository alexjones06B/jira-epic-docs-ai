# Jira Webhook Setup Guide

To automatically trigger documentation generation when an Epic is marked `Done`, configure a Jira Automation rule in your project.

## 1. Create the Automation Rule

**Path:** Project Settings → Automation → Create rule

**Name:** Generate Confluence docs on Epic completion

### Trigger

- **Type:** Issue transitioned
- **When:** Transitioned to `Done`
- **Issue type:** Epic

### Condition

Optional: Filter by project key or labels if needed.

### Action

- **Type:** Send web request

**URL:**  
```
https://your-server.com/generate-epic-doc
```

**Method:** POST

**Headers:**
```
Content-Type: application/json
```

**Body:**
```json
{
  "epicKey": "{{issue.key}}",
  "project": "{{project.key}}",
  "completedBy": "{{initiator.displayName}}"
}
```

---

## 2. Authentication (Optional but Recommended)

If your webhook server is behind authentication, Jira can add a shared secret:

1. Generate a random token (e.g., `openssl rand -hex 32`)
2. Store it in your server's `.env` as `WEBHOOK_SECRET`
3. In the automation rule, add header:
   ```
   X-Webhook-Secret: your-secret-token
   ```
4. Update `app/webhook.py` to verify this header before processing.

---

## 3. Testing

Once the rule is created, transition a test Epic to `Done` in your Jira instance.

Watch server logs:
```
INFO app.webhook: Received webhook for Epic ABC-123 (completed by John Doe)
INFO app.epic_analyser: Successfully generated documentation for ABC-123
```

Check Confluence for the new page: **Epic: ABC-123 – <Epic Name>**

---

## 4. Jira Automation Rule Payload Reference

The rule sends exactly this JSON structure:

```json
{
  "epicKey": "ABC-123",
  "project": "ABC",
  "completedBy": "John Doe"
}
```

If you need additional fields (e.g., completed date, sprint name), extend the Jira rule's JSON body
and update `EpicDocWebhookPayload` in `app/webhook.py`.
