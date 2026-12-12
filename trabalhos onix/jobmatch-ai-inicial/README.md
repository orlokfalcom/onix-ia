# JobMatch AI

Arquitetura inicial do sistema de matching de vagas.

## Componentes
- Backend FastAPI
- PostgreSQL com pgvector
- Redis e Celery
- Frontend Next.js

## Execução no Windows

O projeto roda em contêineres: Python, Node.js, PostgreSQL com pgvector, Redis e as dependências da aplicação são baixados/construídos pelo Docker. Não é necessário instalar essas ferramentas individualmente no Windows. É necessário ter Windows de 64 bits com virtualização habilitada e Docker Desktop com backend WSL 2.

Em um PowerShell aberto na pasta do repositório:

   ```powershell
   .\setup.ps1 -InstallDockerDesktop
   ```

O script baixa o instalador do Docker Desktop do domínio oficial, valida sua assinatura digital e solicita a elevação do Windows para instalá-lo. Se o instalador pedir reinicialização ou configuração do WSL 2, conclua essas etapas e execute `.\setup.ps1` novamente. Depois, o script cria `.env` se necessário, baixa imagens, instala dependências nas imagens e inicia os serviços. Para instalações em que Docker Desktop já está pronto, basta executar `.\setup.ps1`.

O Compose aguarda PostgreSQL e Redis ficarem prontos antes de iniciar a API, e aguarda a API antes de iniciar o frontend. Acesse a interface em <http://localhost:3000> e a documentação interativa da API em <http://localhost:8000/docs>. Para parar os serviços, execute `docker compose down`; os dados do banco permanecem no volume local.

Altere `POSTGRES_PASSWORD` e `JWT_SECRET` no `.env` para valores próprios. Não use os valores de exemplo em produção nem compartilhe o arquivo `.env`.

### Banco de dados existente

Scripts em `/docker-entrypoint-initdb.d` só são executados na primeira inicialização de um volume vazio. Portanto, a montagem de `schema.sql` não atualiza automaticamente volumes existentes. Para um ambiente local descartável, faça backup de dados importantes antes de recriar o volume; em ambientes persistentes, aplique alterações por migrações versionadas em vez de apagar o volume.

## Testes do backend

Execute os testes dentro da mesma imagem do backend, sem instalar Python ou dependências na máquina:

```powershell
docker compose run --build --rm api python -m pytest tests
```

## Estado do projeto

Esta entrega é um esqueleto executável inicial, não a implementação integral dos requisitos RF1–RF6. O endpoint `/matches/score` calcula uma pontuação ponderada sobre os critérios numéricos enviados na requisição; ainda não carrega perfis ou vagas do banco nem executa matching baseado em currículo.
