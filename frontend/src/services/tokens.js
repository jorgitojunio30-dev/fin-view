import { apiRequest } from './api';

export const tokenService = {
  getTokens: async (token) => {
    return apiRequest('/api/tokens/', { method: 'GET' }, token);
  },

  // Retorna { id, name, prefix, token }. O campo `token` só vem nesta resposta.
  createToken: async (token, name) => {
    return apiRequest('/api/tokens/', {
      method: 'POST',
      body: JSON.stringify({ name }),
    }, token);
  },

  revokeToken: async (token, tokenId) => {
    return apiRequest(`/api/tokens/${tokenId}`, {
      method: 'DELETE',
    }, token);
  },
};
