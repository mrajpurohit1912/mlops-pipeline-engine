1. Refactor artifacts manager
    - Add support for storing,versioning and maintaing the dataset


Note: each task/stage will return a result.
        result is combination of metadata and the referace 
        and not the output of the task/stage.(so add a dataset menager for storing and retrieving the dataset in utils so that it can be used in different modules of the codebase)

        but if we add a dataset manager, how task will that dataset_manager(we will use dependency injection to inject dataset manager into orchestroation and then futher it will be passed on to stages and then tasks)

        what will be the uri base_path(cloude,local,data warehouse) + dataset_level(raw,processed,final) + todays_date + dataset_type(if tabuler data then parquet,images then what,videos then what and text then what) + pipeline_run_id + versioning 

        then that result will be passed on to artifacts manager

        artifacts manager will be responsible for storing the artifacts,maintaining and versioning of the artifacts.



src/
├── core/
│   ├── dataset/
│   │   ├── base.py          # DatasetManagerBase
│   │   ├── models.py        # DatasetSaveRequest
│   │   └── __init__.py
│   │
│   ├── artifacts/
│   │   ├── base.py
│   │   ├── models.py
│   │
│   ├── execution/
│   │   ├── metadata.py
│   │   └── context.py
│
├── infrastructure/
│   ├── dataset/
│   │   ├── tabular.py       # DatasetManagerTabular
│   │   ├── image.py
│   │   └── __init__.py
│   │
│   ├── artifacts/
│   │   ├── local.py
│   │   ├── mlflow.py
│   │
├── application/
│   ├── factories/
│   │   ├── dataset_factory.py
│   │   ├── artifact_factory.py
│   │
│   ├── orchestrator/
│   │   └── pipeline_orchestrator.py
│
├── tasks/
├── stages/
├── configuration/
└── main.py



src/
├── domain/
│   ├── entities/
│   ├── value_objects/
│   ├── enums/
│   ├── ports/
│   │   └── artifact_manager.py
│   └── models/
│
├── application/
│   ├── use_cases/
│   ├── services/
│   ├── factories/
│   ├── pipeline/
│   └── config/
│
├── infrastructure/
│   ├── artifact_manager/
│   │   ├── local.py
│   │   ├── s3.py
│   ├── storage/
│   ├── messaging/
│   └── mlflow/
│
├── interfaces/
│   ├── api/
│   ├── cli/
│   └── scheduler/
│
└── main.py

# 02/12/2026 - (todo and findings)
# findings
1. entry point of our project is /home/mahavir/code/python_projects/dynamic_mlops_new/src/main.py, where we are initalizing all our compoents and passing them as input to each other or our orchestrator engine
2. in main.py the first important component we are intalizing after config and runtime component is config parser which is getting initalized by a factory at runtime based on the input config yaml file and default config file.it has a base parser class and we have intalized 2 actual implentaion class to load the config file (YamlParser and JsonParser)
3. the next component we are intalizing is the schema validator which validate the schema of the input config file for triggering our pipeline.
it gets initalized using a factory in runtime based on the name of the schema file,again it has a base class SchemaValidatorBase and 2 actual implementation of base class DefaultSchemaValidator wich utilizes pydantic models(schemas) created at the domain level inside the configuraiton module.
4. then we are intalizing the DAG Generator, which generate a execution plan (plan is basically a list of Stages). stages are intalized based on the input config, stages are initalized using factory which lies at the application layer of the pipeline/project based on the taks_name which comes from the input config. now this task resides at the applicaiton layer and using third party libraies, so ideally they should be the infrastruture  layer.
5. after this DAG generateor is initallized its passed to ConfigurationEngine which executes but even the ConfigurationEngine is passed on to the Our main orchestrator which does executes the complete pipeline and before then few other objects are initalized DatasetManagerFactory,ArtifactManager,etc

# doubts
1. What kind of arcitecture we are following monolith or microservices ?,2. are we following clean arcitecture if yes then which have we properly segeregated all the layers correctly. if no then why which architecture we are using and how all the layers and components are there?
3. which all software design principles and Software design pattenrns are there ?  and which should have been there but currently are missing 

# 05/12/2026 
# doubts
1. explain and understand this in more better way
  • src/dynamic_mlops/domain/schema_validator/ (validators.py, factory.py) and src/dynamic_mlops/domain/schema/ are also still inside domain/ (schema validation of external  
      YAML/JSON inputs is an application/infrastructure concern, leaving only SchemaValidatorBase in domain/).   

2. how to solve the below problem ? by moving dataset_manager_factory.py into infrastrture layer?or how it should be solved as per industry standard entrprise level and clean architecture. 

 • src/dynamic_mlops/application/factories/dataset_manager_factory.py:2 imports dynamic_mlops.infrastructure.dataset_manager.dataset_manager, which violates the layers      
      contract (application is below infrastructure in your [tool.importlinter] layers list, so application cannot import infrastructure!).  

3. How to solve the below problem as per industry standard and enterprise level
  contract (application is below infrastructure in your [tool.importlinter] layers list, so application cannot import infrastructure!).                                       
      • src/dynamic_mlops/application/tasks/data_ingestor.py:4 and src/dynamic_mlops/application/tasks/data_validators.py:6 still import polars directly inside application/.  

uv run ruff check
uv run ruff format
 uv run lint-imports
 uv run basedpyright   
 uv run pytest       

 understand this in better way
     • Configure pre-commit locally so every git commit runs ruff + ruff-format before code enters history.
      • Configure GitHub Actions to run ruff check src/ and ruff format --check src/ (without --fix) so unformatted or lint-failing PRs cannot be merged.

###################################
like here should i remove the string in enum?
class ExecutionStatus(str, Enum):
    """
    Status of the execution
    """

    PENDING: str = "PENDING"
    RUNNING: str = "RUNNING"
    COMPLETED: str = "COMPLETED"
    FAILED: str = "FAILED"

so for second issue if i remove the pipeline_id, then how/from where the pipeline_id will be passed into the context?
############################################################
 4. Bare dict without type arguments (~25 cascading warnings): 
      • dict without [K, V] (domain/config_parser/base.py, domain/artifacts_core/models.py, local_store.py, parsers.py) becomes dict[Unknown, Unknown], poisoning every downstream
      variable.
      • Fix: Annotate as dict[str, object].
# what to define and how to define