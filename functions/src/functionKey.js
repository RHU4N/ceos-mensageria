'use strict';
// Substitui o authLevel "function" do Azure em outros hosts. Falha fechada.
const { createHash, timingSafeEqual } = require('node:crypto');

const digest = (value) => createHash('sha256').update(value).digest();

function hasFunctionKey(request, env = process.env) {
  const expected = env.CEOS_FUNCTION_KEY;
  if (!expected || expected.length < 32) return false;
  const provided = request.headers.get('x-functions-key') || new URL(request.url).searchParams.get('code') || '';
  return timingSafeEqual(digest(provided), digest(expected));
}

module.exports = { hasFunctionKey };
