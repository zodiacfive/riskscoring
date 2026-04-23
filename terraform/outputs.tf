output "api_url" {
  value = "https://${azurerm_container_app.api.latest_revision_fqdn}"
}

output "openai_endpoint" {
  value = azurerm_cognitive_account.openai.endpoint
}

output "acr_login_server" {
  value = azurerm_container_registry.main.login_server
}
