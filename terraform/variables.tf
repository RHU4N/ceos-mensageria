variable "location" {
  type        = string
  description = "Regiao Azure. O servico Flex tambem depende de disponibilidade por assinatura."
  default     = "eastus2"
  validation {
    condition     = contains(["centralus", "eastus2", "mexicocentral", "canadacentral", "northcentralus"], var.location)
    error_message = "Use centralus, eastus2, mexicocentral, canadacentral ou northcentralus."
  }
}

variable "enable_monitoring" {
  type        = bool
  description = "Criar Application Insights e Log Analytics (podem gerar custos)."
  default     = false
}
