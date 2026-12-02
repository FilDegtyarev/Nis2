# P32. Alea-BFT: асинхронная репликация с византийскими отказами

**Проектное задание:** [Alea-BFT](https://distsys.ru/osukhoroslov/nis2/src/branch/main/project-tasks/p32-alea-bft.md)

**Участники:**

- Дегтярев Филипп
- Артем Коновалов
- Эйбатов Эмиль

## Сокращённый запуск
На данный момент возможна ручная установка:
Для начала в корне репозитория нужно скачать внешний репозиторий(содержащий alea-bft) с помощью: 

```bash
mkdir external && cd external

curl -fL https://codeload.github.com/diogoantunes25/AleaBFT/tar.gz/543786ef199a -o source.tar.gz

tar -xzf source.tar.gz && cd AleaBFT-543786ef199a
```

Далее нужно исправить ошибку сборки у скачанного проекта, подробнее описано в [01.md](nis/checkpoints/01.md)

После чего нужно перейти к корню репозитория и собрать проект и запустить тестовый прогон. Код для этих действий указан в [build.sh](src/build.sh) и в [simple.py](src/simple.py) соответственно, содержание описано в [01.md](nis/checkpoints/01.md)

И выполняется командами соответственно:
```bash
cd src && chmod +x build.sh && ./build.sh && python3 simple.py
```

## Внешний клиент КТ-2

Клиент принимает CSV с заголовком `tid,replica`. Для проверки одного запроса используйте `src/workload/one.csv`, для серии — `src/workload/40.csv`. Клиент отправляет 10 запросов/с. Тело запроса — ID, записанный как 128-байтовое целое в big-endian.

В образе стенда нужны Python 3 и Python-модули из двух исходных gRPC-контрактов Alea-BFT. Выполните эти команды при сборке в каталоге `alea-java/contract/src/main/proto` внешней зависимости.

```sh
python3 -m pip install grpcio==1.62.3 grpcio-tools==1.62.3
mkdir -p /opt/alea-grpc
python3 -m grpc_tools.protoc -I. --python_out=/opt/alea-grpc --grpc_python_out=/opt/alea-grpc ClientService.proto Setup6Service.proto
```

Стенд запускает четыре реплики и клиент в одном контейнере. Смонтируйте `src/workload/` в `/workload`, каталог прогона — в `/run`, выбранный вход сохраните как `/run/input.csv`. Затем запустите клиент.

```sh
sh /workload/run.sh /run/input.csv /run/sent.csv
```

`sent.csv` содержит ID и адресат каждого запроса, переданного в gRPC-поток. Обработку проверяют по паре событий `in` и `out` с тем же ID в `replicaN.results` адресата.

## Навигация

- [Описание проекта](nis/project.md)
- [План эксперимента](nis/experiment-plan.md)
- [Контрольная точка 1](nis/checkpoints/01.md)
- [Контрольная точка 2](nis/checkpoints/02.md)
- [Контрольная точка 3](nis/checkpoints/03.md)
- [Состояние проекта](nis/status.md)
- [Результаты](nis/results.md)
- [Финальная версия](nis/final.md)
- Код: [путь]
- Тесты: [путь]
- Данные: [путь или описание внешнего хранилища]
