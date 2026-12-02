# Instagram pela API oficial (grátis, sem risco de ban)

Usamos a **Instagram API com login do Instagram** (`graph.instagram.com`), a forma oficial da Meta.
Não precisa de Página do Facebook nem de hospedar o vídeo: o arquivo sobe direto do PC (upload resumível).
Tudo grátis. Limite: 100 publicações por 24 h.

## Parte 1 — Você faz uma vez (≈ 15 min)

### 1. Conta Profissional
No app do Instagram (@napraticaofc): **Configurações → Tipo de conta e ferramentas → Mudar para conta profissional → Criador de conteúdo**.
Categoria sugerida: "Educação" ou "Ciência e tecnologia". Pode deixar contato/endereço em branco.

### 2. Conta de desenvolvedor Meta
Em https://developers.facebook.com → **Começar** → entre com uma conta do Facebook sua (é só para o painel; ela não aparece na página).

### 3. Criar o app
1. **Meus apps → Criar app**.
2. Caso de uso: **"Gerenciar mensagens e conteúdo no Instagram"** (Instagram API).
3. Nome: `Na Pratica Publicador` (qualquer nome). Tipo: Empresa, se perguntar.

### 4. Gerar o token
1. No app: **Casos de uso → Instagram → Configuração da API com login do Instagram**.
2. Em **"Gerar tokens de acesso"** → **Adicionar conta** → entre com a @napraticaofc e autorize.
   Permissões necessárias: `instagram_business_basic`, `instagram_business_content_publish`,
   `instagram_business_manage_comments` (as duas últimas para publicar e ler/responder comentários).
3. Clique em **Gerar token** e copie. Ele vale 60 dias (o script renova).
4. Anote também o **ID da conta do Instagram** que aparece ao lado (número longo).

> O app fica em "modo de desenvolvimento". Para usar só na sua própria conta, **não precisa** de revisão da Meta.

### 5. Guardar no projeto (nunca em arquivo versionado)
Crie o arquivo `.env` na raiz do projeto (já está no `.gitignore`):

```
IG_ACCESS_TOKEN=cole_o_token_aqui
IG_USER_ID=cole_o_id_aqui
```

Não mande o token no chat. O Claude só verifica se as variáveis existem, sem mostrar os valores.

## Parte 2 — Uso (ferramentas/instagram.py)

```powershell
python ferramentas/instagram.py verificar
```
Confere token, conta e quanto do limite diário já foi usado.

```powershell
python ferramentas/instagram.py publicar episodios/ep001-motor-inducao
```
Mostra o que seria publicado (vídeo, legenda tirada do `publicacao.md`, tamanho). **Não publica.**

```powershell
python ferramentas/instagram.py publicar episodios/ep001-motor-inducao --confirmar
```
Publica de verdade como Reels. Só rodar depois de você aprovar.

```powershell
python ferramentas/instagram.py metricas
```
Views, alcance, curtidas, comentários, salvamentos, compartilhamentos e tempo médio assistido dos últimos Reels.

```powershell
python ferramentas/instagram.py renovar-token
```
Estende o token por mais 60 dias (rode uma vez por mês; o script avisa).

## Regras
- Publicar sempre com aprovação explícita (regra do projeto).
- Nada de automação de seguir/curtir/comentar em massa: isso não existe na API oficial e é o que dá ban.
- Token vazou? Em developers.facebook.com → app → Instagram → remova a conta e gere outro.
