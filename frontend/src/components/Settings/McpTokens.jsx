import { useEffect, useState } from 'react';
import { Copy, KeyRound, Trash2 } from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';
import { useToast } from '../UI/Toast';
import { useConfirm } from '../UI/ConfirmDialog';
import { tokenService } from '../../services/tokens';
import Card from '../UI/Card';
import Button from '../UI/Button';
import Input from '../UI/Input';

// Em produção VITE_API_URL aponta para o backend; em dev o Vite faz proxy de /mcp.
const MCP_URL = `${import.meta.env.VITE_API_URL || window.location.origin}/mcp`;

function formatarData(iso) {
  if (!iso) return '—';
  return new Date(iso).toLocaleString('pt-BR');
}

export default function McpTokens() {
  const { usuario } = useAuth();
  // Funções estáveis (useCallback no provider): evitam refazer a requisição a cada render.
  const { sucesso: toastSucesso, erro: toastErro } = useToast();
  const confirmar = useConfirm();

  const [tokens, setTokens] = useState([]);
  const [carregando, setCarregando] = useState(true);
  const [versao, setVersao] = useState(0);
  const [nome, setNome] = useState('');
  const [criando, setCriando] = useState(false);
  // Token recém-criado. Só existe aqui, em memória, até o usuário fechar o aviso.
  const [novoToken, setNovoToken] = useState(null);

  useEffect(() => {
    let ativo = true;
    (async () => {
      try {
        const idToken = await usuario.getIdToken();
        const lista = await tokenService.getTokens(idToken);
        if (ativo) setTokens(lista);
      } catch {
        if (ativo) toastErro('Erro ao carregar os tokens de acesso.');
      } finally {
        if (ativo) setCarregando(false);
      }
    })();
    return () => {
      ativo = false;
    };
  }, [usuario, toastErro, versao]);

  const recarregar = () => setVersao((v) => v + 1);
  async function handleCriar(e) {
    e.preventDefault();
    if (!nome.trim()) return;
    try {
      setCriando(true);
      const idToken = await usuario.getIdToken();
      const criado = await tokenService.createToken(idToken, nome.trim());
      setNovoToken(criado);
      setNome('');
      recarregar();
    } catch (err) {
      toastErro(err.message || 'Erro ao gerar token.');
    } finally {
      setCriando(false);
    }
  }

  async function handleRevogar(item) {
    const ok = await confirmar(
      `Revogar o token "${item.name}"? Clientes que usam esse token perdem o acesso na hora.`
    );
    if (!ok) return;
    try {
      const idToken = await usuario.getIdToken();
      await tokenService.revokeToken(idToken, item.id);
      toastSucesso('Token revogado.');
      if (novoToken?.id === item.id) setNovoToken(null);
      recarregar();
    } catch {
      toastErro('Erro ao revogar token.');
    }
  }

  async function copiar(texto, mensagem) {
    try {
      await navigator.clipboard.writeText(texto);
      toastSucesso(mensagem);
    } catch {
      toastErro('Não foi possível copiar. Selecione o texto e copie manualmente.');
    }
  }

  const configCliente = JSON.stringify(
    {
      mcpServers: {
        finview: {
          url: MCP_URL,
          headers: { Authorization: `Bearer ${novoToken?.token ?? '<seu-token>'}` },
        },
      },
    },
    null,
    2
  );

  return (
    <Card className="settings-card" style={{ marginTop: '20px' }}>
      <h3>Acesso via MCP</h3>
      <p className="mcp-texto">
        Gere um token para conectar um assistente de IA (cliente MCP) às suas finanças.
        O assistente poderá ler, criar, editar e excluir seus dados, como você faz aqui.
        Dê um nome que identifique onde o token será usado.
      </p>

      <form onSubmit={handleCriar} className="mcp-form">
        <Input
          label="Nome do token"
          id="mcp-nome"
          valor={nome}
          onChange={(e) => setNome(e.target.value)}
          placeholder="Ex.: Claude Desktop"
          maxLength={50}
        />
        <Button tipo="submit" carregando={criando} disabled={!nome.trim()}>
          <KeyRound size={16} /> Gerar token
        </Button>
      </form>

      {novoToken && (
        <div className="mcp-novo-token">
          <strong>Copie o token agora. Ele não será exibido novamente.</strong>
          <code className="mcp-codigo">{novoToken.token}</code>
          <div className="mcp-acoes">
            <Button tamanho="sm" onClick={() => copiar(novoToken.token, 'Token copiado!')}>
              <Copy size={14} /> Copiar token
            </Button>
            <Button
              tamanho="sm"
              variante="secundario"
              onClick={() => copiar(configCliente, 'Configuração copiada!')}
            >
              <Copy size={14} /> Copiar configuração
            </Button>
            <Button tamanho="sm" variante="secundario" onClick={() => setNovoToken(null)}>
              Já copiei
            </Button>
          </div>
        </div>
      )}

      <h4 className="mcp-subtitulo">Configuração do cliente</h4>
      <p className="mcp-texto">
        Endereço do servidor: <code>{MCP_URL}</code>. Em clientes que aceitam servidor MCP por HTTP,
        use a configuração abaixo. Nos demais, use a ponte <code>npx mcp-remote</code> com o header{' '}
        <code>Authorization: Bearer &lt;seu-token&gt;</code>.
      </p>
      <pre className="mcp-codigo mcp-config">{configCliente}</pre>

      <h4 className="mcp-subtitulo">Tokens ativos</h4>
      {carregando ? (
        <p className="mcp-texto">Carregando...</p>
      ) : tokens.length === 0 ? (
        <p className="mcp-texto">Você ainda não gerou nenhum token.</p>
      ) : (
        <ul className="mcp-lista">
          {tokens.map((item) => (
            <li key={item.id} className="mcp-item">
              <div className="mcp-item-info">
                <strong>{item.name}</strong>
                <span>
                  <code>{item.prefix}…</code> · criado em {formatarData(item.createdAt)} · último uso:{' '}
                  {formatarData(item.lastUsedAt)}
                </span>
              </div>
              <Button
                tamanho="sm"
                variante="perigo"
                onClick={() => handleRevogar(item)}
                aria-label={`Revogar token ${item.name}`}
              >
                <Trash2 size={14} /> Revogar
              </Button>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
