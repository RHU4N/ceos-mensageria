#pragma once
#include <stdint.h>

namespace ceos {
constexpr uint8_t MAX_ATTEMPTS = 6;
inline bool transportAllowed(bool demo, bool privateEnabled, bool sameIdentity, bool publicGateway) {
  return !demo && privateEnabled && sameIdentity && !publicGateway;
}
inline bool authenticationRejected(int code) { return code == 401 || code == 403; }
inline bool permanentFailure(int code) {
  return code == 400 || authenticationRejected(code) || code == 404 || code == 409 || code == 410 || code == 422;
}
inline bool pauseDelivery(int code, uint8_t attempts) {
  return code != 202 && (permanentFailure(code) || attempts >= MAX_ATTEMPTS);
}
inline uint32_t retryDelayMs(uint8_t attempt, uint32_t entropy) {
  const uint32_t base = attempt >= 7 ? 60000UL : (1000UL << (attempt ? attempt - 1 : 0));
  return base + entropy % 501;
}
}
