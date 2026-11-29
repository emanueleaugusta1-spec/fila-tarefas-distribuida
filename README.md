# Fila de Tarefas Distribuída: emissão de notas fiscais (simulada)

Trabalho final de **Sistemas Distribuídos** (IFG Inhumas, prof. Leandro Alexandre Freitas).
Integrantes: _Amanda Oliveira, Emanuele Lopes e Lucas Renovato_

## Cenário

Um sistema recebe pedidos de emissão de notas fiscais. Cada nota entra em uma fila e é processada por um *worker*. A emissão é simulada (cada nota demora cerca de 2 s). Com vários workers trabalhando em paralelo, o sistema precisa **distribuir bem a carga** e **continuar funcionando se um worker cair**.

## Arquitetura

```
 dispatcher ──(escolhe worker)──► RabbitMQ ──► fila-1 ──► worker 1
     │                              │        ► fila-2 ──► worker 2
     │ lê heartbeat                 │        ► fila-3 ──► worker 3
     ▼                              │
   Redis ◄──────── heartbeat ───────┘ (cada worker renova worker:<id> a cada 3 s)
```

- **Dispatcher:** recebe as notas e decide para qual worker enviar cada uma.
- **Workers (3 réplicas):** cada um consome a **própria fila** (`fila-<id>`), processa a nota e só então confirma (*ack*).
- **RabbitMQ:** middleware de comunicação indireta (fila de mensagens, ack manual, mensagens persistentes).
- **Redis:** guarda o heartbeat dos workers.
- **Docker Swarm:** VIM que implanta e mantém os serviços no ar.

## Algoritmos implementados pelo grupo

**1. Balanceamento de carga: Power of Two Choices (P2C).**
Para cada nota, o dispatcher sorteia 2 workers vivos, compara a **carga** de cada um (número de mensagens aguardando na fila do worker, lido do RabbitMQ) e envia a nota ao menos carregado. Evita consultar todos os workers a cada nota e mantém as filas equilibradas.

**2. Tolerância a falhas: detecção por heartbeat.**
Cada worker grava `worker:<id>` no Redis com validade de 10 s e renova a cada 3 s. O dispatcher só escolhe workers cuja chave existe. Se um worker cai, a chave expira em até 10 s e ele deixa de receber notas. As notas já enviadas a ele ficam **guardadas na fila** (persistente, com ack manual) e são processadas quando ele volta.

## Ferramentas

RabbitMQ 4, Redis 7, Python 3.12 (`pika`, `redis`), Docker, Docker Swarm.

## Como executar (Docker Swarm, uma máquina)

Pré-requisitos: **Docker Desktop** e **Git**.

```bash
git clone https://github.com/emanueleaugusta1-spec/fila-tarefas-distribuida.git
cd fila-tarefas-distribuida

docker build -t fila-app:1 .
docker swarm init
docker stack deploy --resolve-image never -c stack.yml fila

docker stack services fila
```

Espere uns 30 s. Devem aparecer `rabbitmq 1/1`, `redis 1/1`, `worker 3/3` e `dispatcher 0/0`.
Painel do RabbitMQ: http://localhost:15672 (usuário `guest`, senha `guest`).

### Enviar notas

```bash
docker service scale fila_dispatcher=1
docker service logs -f fila_dispatcher
```

Para enviar de novo: `docker service update --force fila_dispatcher`.
No fim do log aparece `total por worker`, com as 200 notas divididas de forma equilibrada.

### Demonstração de falha

Com o dispatcher rodando, remova uma réplica de worker:

```bash
docker service scale fila_worker=2
```

Em até 10 s a chave do worker removido some do Redis e ele deixa de receber notas. Depois traga-o de volta:

```bash
docker service scale fila_worker=3
```

O worker retoma a própria fila e processa as notas que ficaram esperando.

### Encerrar

```bash
docker stack rm fila
docker swarm leave --force
```

## Limitações conhecidas

- RabbitMQ, Redis e o dispatcher são pontos únicos de falha. O sistema tolera a queda de **workers**.
- As notas de um worker caído ficam na fila dele até ele voltar (não são reencaminhadas).
- A detecção de falha leva até 10 s.
- Sem idempotência: se um worker cair depois de emitir e antes do ack, a nota pode ser processada duas vezes (entrega *at-least-once*).

## Arquivos

| Arquivo | Função |
|---|---|
| `worker.py` | consome a fila do worker e envia heartbeat |
| `dispatcher.py` | escolhe o worker (P2C) e publica as notas |
| `Dockerfile` | imagem usada por workers e dispatcher |
| `stack.yml` | descrição dos serviços para o Swarm |
| `docker-compose.yml` | só RabbitMQ e Redis, para desenvolvimento local |
| `enviar.py` | envia notas de teste para uma fila |
