# Guia de Execução — Pedidos Veloz

Passo a passo completo para Windows (CMD), do zero até rodar tudo e publicar no GitHub.

---

## PARTE 1 — Instalar as ferramentas necessárias

Você precisa de 3 programas. Instale nesta ordem:

### 1.1 Docker Desktop (obrigatório)
1. Baixe em: https://www.docker.com/products/docker-desktop/
2. Instale e reinicie o computador quando pedir.
3. Abra o Docker Desktop e espere o ícone da baleia ficar "Running" (verde) na bandeja do sistema.
4. Para confirmar que instalou certo, abra o **CMD** (tecla Windows → digite `cmd` → Enter) e rode:
   ```cmd
   docker --version
   docker compose version
   ```
   Se aparecer um número de versão em cada comando, está certo.

### 1.2 Git (obrigatório para o GitHub)
1. Baixe em: https://git-scm.com/downloads
2. Instale com as opções padrão (pode ir clicando "Next" em tudo).
3. Confirme no CMD:
   ```cmd
   git --version
   ```

### 1.3 (Opcional, só se quiser testar o Kubernetes local) kubectl + Minikube
Só é necessário se você quiser demonstrar o Kubernetes rodando de verdade, além do
Docker Compose. Não é obrigatório para o MVP — o Compose já cobre o "ambiente local".
Se quiser fazer isso, veja a **Parte 5** deste guia.

---

## PARTE 2 — Onde salvar a pasta do projeto

1. Crie uma pasta fixa para seus projetos, por exemplo: `C:\Projetos\`
2. Baixe o arquivo `pedidos-veloz-projeto-completo.zip` que te enviei.
3. Extraia (botão direito → "Extrair tudo...") dentro de `C:\Projetos\`.
4. Você deve ficar com a pasta: `C:\Projetos\pedidos-veloz\`

Evite salvar dentro do OneDrive ou em pastas com espaço/acento no caminho — pode dar
problema com o Docker em alguns casos. `C:\Projetos\pedidos-veloz` é um caminho seguro.

---

## PARTE 3 — Rodando o projeto localmente (Docker Compose)

Abra o **CMD** e navegue até a pasta do projeto:

```cmd
cd C:\Projetos\pedidos-veloz
```

### 3.1 Criar o arquivo de variáveis de ambiente
```cmd
copy .env.example .env
```

### 3.2 Subir tudo com um único comando
```cmd
docker compose up --build
```
Isso vai:
- Baixar as imagens base (na primeira vez demora alguns minutos)
- Construir as imagens de cada serviço
- Subir Postgres, estoque-service, pagamentos-service, pedidos-service e api-gateway

Você vai ver os logs de todos os serviços rolando no mesmo terminal. Quando parar de
aparecer erro e você ver mensagens tipo `Booting worker` repetidas, está tudo de pé.

**Deixe essa janela do CMD aberta** (é ela que está rodando o ambiente). Para parar,
aperte `Ctrl + C` nela.

### 3.3 Testar se está funcionando (em uma SEGUNDA janela do CMD)
Abra um novo CMD (sem fechar o primeiro) e rode:

```cmd
curl http://localhost:8080/healthz
```
Deve responder algo como `{"service":"api-gateway","status":"ok",...}`.

Agora crie um pedido de verdade:
```cmd
curl -X POST http://localhost:8080/api/pedidos -H "Content-Type: application/json" -d "{\"sku\": \"sku-001\", \"quantidade\": 2, \"valor\": 259.90}"
```
> No CMD do Windows as aspas duplas internas precisam ser escapadas com `\"` como acima
> (diferente do Mac/Linux). Se preferir, use o Postman ou o Insomnia para testar em vez
> do `curl` — é mais visual.

Para listar os pedidos criados:
```cmd
curl http://localhost:8080/api/pedidos
```

### 3.4 Ver os logs de um serviço específico (opcional)
Em outra janela do CMD, dentro da pasta do projeto:
```cmd
docker compose logs -f pedidos-service
```
`Ctrl + C` para sair do modo "seguir logs".

### 3.5 Derrubar o ambiente
Na janela onde rodou o `docker compose up`, aperte `Ctrl + C`. Depois, para remover
containers e (opcionalmente) apagar os dados do banco:
```cmd
docker compose down
```
Se quiser também apagar o volume do Postgres (começar do zero):
```cmd
docker compose down -v
```

### Erros comuns nesta parte
| Erro | Causa provável | Solução |
|---|---|---|
| `docker: command not found` | Docker Desktop não está aberto/instalado | Abra o Docker Desktop e espere ficar "Running" |
| `port is already allocated` | Porta 8080 ou 5432 já em uso | Feche outro programa usando a porta, ou troque a porta no `docker-compose.yml` |
| `pedidos-service` reiniciando em loop | Postgres ainda não subiu | Espere mais alguns segundos, o serviço tem retry automático |

---

## PARTE 4 — Publicando no GitHub

### 4.1 Criar uma conta e um repositório no GitHub
1. Crie conta em https://github.com (se ainda não tiver).
2. Clique no `+` no canto superior direito → **New repository**.
3. Nome sugerido: `pedidos-veloz`. Deixe **Public** (ou Private, se preferir).
4. **Não** marque "Add a README" (você já tem um). Clique em **Create repository**.
5. O GitHub vai te mostrar uma URL parecida com:
   `https://github.com/SEU_USUARIO/pedidos-veloz.git` — guarde ela.

### 4.2 Enviar o projeto pelo CMD
Ainda dentro de `C:\Projetos\pedidos-veloz`, rode um comando de cada vez:

```cmd
git init
git add .
git commit -m "Primeira versao do projeto Pedidos Veloz"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/pedidos-veloz.git
git push -u origin main
```

Na primeira vez, o Windows vai abrir uma janela pedindo para você logar no GitHub —
faça o login normalmente pelo navegador que abrir.

Se pedir seu nome/e-mail antes do commit (erro `Please tell me who you are`), rode antes:
```cmd
git config --global user.name "Seu Nome"
git config --global user.email "seu-email@exemplo.com"
```
E repita o `git commit` acima.

### 4.3 Confirmar que subiu
Acesse `https://github.com/SEU_USUARIO/pedidos-veloz` no navegador — os arquivos devem
aparecer lá.

### 4.4 Sobre o arquivo .env
Repare que o `.gitignore` não existe ainda no projeto — vamos criar um rapidinho para
não subir o `.env` (mesmo sendo só valores de exemplo, é boa prática nunca versionar
esse arquivo). No CMD:
```cmd
echo .env > .gitignore
git add .gitignore
git rm --cached .env
git commit -m "Ignora o arquivo .env"
git push
```

### 4.5 Ativando o pipeline de CI/CD (opcional, avançado)
O arquivo `.github/workflows/ci-cd.yaml` já vai junto no `git push` acima e o GitHub
**detecta e roda automaticamente** os estágios de lint/teste/scan a cada push — sem
configuração extra. Vá na aba **Actions** do seu repositório no GitHub para ver rodando.

Os estágios de **build/push de imagem** e **deploy** exigem configurar Secrets do
repositório (Settings → Secrets and variables → Actions), pois dependem de um cluster
Kubernetes real (que este projeto não provisiona automaticamente — veja `terraform/README.md`).
Para a entrega acadêmica, é perfeitamente aceitável deixar esses estágios documentados
e visíveis no pipeline sem executá-los de fato contra um cluster de nuvem pago; explique
isso no vídeo, mostrando que o pipeline existe e os primeiros estágios (lint, teste, scan)
já rodam de verdade a cada push.

---

## PARTE 5 (opcional) — Rodando em Kubernetes localmente com Minikube

Só faça esta parte se quiser demonstrar o Kubernetes rodando de verdade no vídeo, além
do Docker Compose. Exige mais recursos de máquina (pelo menos 4GB de RAM livres).

### 5.1 Instalar
1. **kubectl**: https://kubernetes.io/docs/tasks/tools/install-kubectl-windows/
   (baixe o `.exe`, coloque em uma pasta, adicione ao PATH do Windows)
2. **Minikube**: https://minikube.sigs.k8s.io/docs/start/ (baixe o instalador `.exe` para Windows)

Confirme no CMD:
```cmd
kubectl version --client
minikube version
```

### 5.2 Subir o cluster local
```cmd
minikube start
```
Isso demora alguns minutos na primeira vez.

### 5.3 Construir as imagens DENTRO do Minikube
O Minikube tem seu próprio Docker interno, separado do Docker Desktop. Para ele
enxergar as imagens que você construiu, aponte o terminal para o Docker do Minikube:
```cmd
minikube docker-env --shell cmd
```
Esse comando imprime alguns comandos `SET`. Copie e cole o que ele mostrar na tela,
execute-os, e SÓ DEPOIS rode os builds abaixo (na mesma janela do CMD):
```cmd
cd C:\Projetos\pedidos-veloz
docker build -t registry.example.com/pedidos-veloz/api-gateway:1.0.0 .\api-gateway
docker build -t registry.example.com/pedidos-veloz/pedidos-service:1.0.0 .\pedidos-service
docker build -t registry.example.com/pedidos-veloz/pagamentos-service:1.0.0 .\pagamentos-service
docker build -t registry.example.com/pedidos-veloz/estoque-service:1.0.0 .\estoque-service
```

### 5.4 Criar o Secret e aplicar os manifests
```cmd
kubectl create namespace pedidos-veloz
kubectl create secret generic pedidos-veloz-secrets --namespace=pedidos-veloz --from-literal=DB_USER=pedidos_user --from-literal=DB_PASSWORD=minhasenha123
kubectl apply -f k8s\base\namespace.yaml
kubectl apply -f k8s\base\configmap.yaml
kubectl apply -f k8s\base\postgres.yaml
kubectl apply -f k8s\base\estoque.yaml
kubectl apply -f k8s\base\pagamentos.yaml
kubectl apply -f k8s\base\pedidos.yaml
kubectl apply -f k8s\base\api-gateway.yaml
kubectl apply -f k8s\base\hpa.yaml
```
> Nota: o `network-policy.yaml` exige que o cluster tenha um plugin de rede compatível
> com NetworkPolicy (o driver padrão do Minikube não suporta por padrão). Para fins de
> demonstração em vídeo, pode aplicar tudo, exceto esse arquivo, ou usar
> `minikube start --cni=calico`.

### 5.5 Acompanhar e acessar
```cmd
kubectl get pods -n pedidos-veloz -w
```
Espere todos ficarem `Running` e `READY 1/1` (Ctrl+C para sair do modo de observação).

Para acessar o Gateway sem precisar configurar Ingress:
```cmd
kubectl port-forward -n pedidos-veloz svc/api-gateway 8080:8080
```
E em outra janela do CMD, teste igual fez no Compose:
```cmd
curl http://localhost:8080/healthz
```

### 5.6 Derrubar o cluster local
```cmd
minikube stop
minikube delete
```

---

## Checklist final antes de gravar o vídeo e entregar
- [ ] `docker compose up --build` sobe sem erro
- [ ] `curl` de criação de pedido responde `"status":"CONFIRMADO"`
- [ ] Projeto publicado no GitHub, README visível
- [ ] Aba **Actions** do GitHub mostra o pipeline rodando (pelo menos lint/teste/scan)
- [ ] (opcional) Minikube com os Pods `Running`
- [ ] Vídeo gravado seguindo `docs/roteiro-video.md`, publicado como não listado
- [ ] Link do vídeo colado no README.md e no relatório da parte prática
