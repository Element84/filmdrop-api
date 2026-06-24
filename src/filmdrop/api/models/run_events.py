from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from functools import cached_property
from typing import Annotated, Any, Literal

from cirrus.management.task_logs import parse_log_metadata
from pydantic import (
    BaseModel,
    Discriminator,
    Field,
    Tag,
    computed_field,
    model_validator,
)

from .link import Link
from .logs import BatchTaskLogParams, LambdaTaskLogParams


class WorkflowRunEventType(StrEnum):
    """Enumeration of AWS Step Functions history event types."""

    ACTIVITY_FAILED = 'ActivityFailed'
    ACTIVITY_SCHEDULED = 'ActivityScheduled'
    ACTIVITY_SCHEDULE_FAILED = 'ActivityScheduleFailed'
    ACTIVITY_STARTED = 'ActivityStarted'
    ACTIVITY_SUCCEEDED = 'ActivitySucceeded'
    ACTIVITY_TIMED_OUT = 'ActivityTimedOut'
    CHOICE_STATE_ENTERED = 'ChoiceStateEntered'
    CHOICE_STATE_EXITED = 'ChoiceStateExited'
    EXECUTION_ABORTED = 'ExecutionAborted'
    EXECUTION_FAILED = 'ExecutionFailed'
    EXECUTION_STARTED = 'ExecutionStarted'
    EXECUTION_SUCCEEDED = 'ExecutionSucceeded'
    EXECUTION_TIMED_OUT = 'ExecutionTimedOut'
    FAIL_STATE_ENTERED = 'FailStateEntered'
    LAMBDA_FUNCTION_FAILED = 'LambdaFunctionFailed'
    LAMBDA_FUNCTION_SCHEDULED = 'LambdaFunctionScheduled'
    LAMBDA_FUNCTION_SCHEDULE_FAILED = 'LambdaFunctionScheduleFailed'
    LAMBDA_FUNCTION_STARTED = 'LambdaFunctionStarted'
    LAMBDA_FUNCTION_START_FAILED = 'LambdaFunctionStartFailed'
    LAMBDA_FUNCTION_SUCCEEDED = 'LambdaFunctionSucceeded'
    LAMBDA_FUNCTION_TIMED_OUT = 'LambdaFunctionTimedOut'
    MAP_ITERATION_ABORTED = 'MapIterationAborted'
    MAP_ITERATION_FAILED = 'MapIterationFailed'
    MAP_ITERATION_STARTED = 'MapIterationStarted'
    MAP_ITERATION_SUCCEEDED = 'MapIterationSucceeded'
    MAP_STATE_ABORTED = 'MapStateAborted'
    MAP_STATE_ENTERED = 'MapStateEntered'
    MAP_STATE_EXITED = 'MapStateExited'
    MAP_STATE_FAILED = 'MapStateFailed'
    MAP_STATE_STARTED = 'MapStateStarted'
    MAP_STATE_SUCCEEDED = 'MapStateSucceeded'
    PARALLEL_STATE_ABORTED = 'ParallelStateAborted'
    PARALLEL_STATE_ENTERED = 'ParallelStateEntered'
    PARALLEL_STATE_EXITED = 'ParallelStateExited'
    PARALLEL_STATE_FAILED = 'ParallelStateFailed'
    PARALLEL_STATE_STARTED = 'ParallelStateStarted'
    PARALLEL_STATE_SUCCEEDED = 'ParallelStateSucceeded'
    PASS_STATE_ENTERED = 'PassStateEntered'  # noqa: S105
    PASS_STATE_EXITED = 'PassStateExited'  # noqa: S105
    SUCCEED_STATE_ENTERED = 'SucceedStateEntered'
    SUCCEED_STATE_EXITED = 'SucceedStateExited'
    TASK_FAILED = 'TaskFailed'
    TASK_SCHEDULED = 'TaskScheduled'
    TASK_STARTED = 'TaskStarted'
    TASK_START_FAILED = 'TaskStartFailed'
    TASK_STATE_ABORTED = 'TaskStateAborted'
    TASK_STATE_ENTERED = 'TaskStateEntered'
    TASK_STATE_EXITED = 'TaskStateExited'
    TASK_SUBMIT_FAILED = 'TaskSubmitFailed'
    TASK_SUBMITTED = 'TaskSubmitted'
    TASK_SUCCEEDED = 'TaskSucceeded'
    TASK_TIMED_OUT = 'TaskTimedOut'
    WAIT_STATE_ABORTED = 'WaitStateAborted'
    WAIT_STATE_ENTERED = 'WaitStateEntered'
    WAIT_STATE_EXITED = 'WaitStateExited'
    MAP_RUN_ABORTED = 'MapRunAborted'
    MAP_RUN_FAILED = 'MapRunFailed'
    MAP_RUN_STARTED = 'MapRunStarted'
    MAP_RUN_SUCCEEDED = 'MapRunSucceeded'
    EXECUTION_REDRIVEN = 'ExecutionRedriven'
    MAP_RUN_REDRIVEN = 'MapRunRedriven'
    EVALUATION_FAILED = 'EvaluationFailed'


class HistoryEventExecutionDataDetails(BaseModel):
    truncated: bool


class WorkflowRunEventDetails(BaseModel):
    """Base model for history event detail objects."""

    @model_validator(mode='before')
    @classmethod
    def base_munger(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        if 'resourceType' in data:
            data['resource_type'] = data.pop('resourceType')
        if 'inputDetails' in data:
            data['input_details'] = data.pop('inputDetails')
        if 'outputDetails' in data:
            data['output_details'] = data.pop('outputDetails')
        if 'logMetadata' in data:
            data['log_metadata'] = data.pop('logMetadata')

        return data

    pass


class MapStateStartedEventDetails(WorkflowRunEventDetails):
    length: int | None = None


class ExecutionRedrivenEventDetails(WorkflowRunEventDetails):
    redriveCount: int | None = None  # noqa: N815


class MapRunRedrivenEventDetails(WorkflowRunEventDetails):
    mapRunArn: str | None = None  # noqa: N815
    redriveCount: int | None = None  # noqa: N815


class ExecutionStartedEventDetails(WorkflowRunEventDetails):
    """Details for ExecutionStarted events."""

    input: str | None = None
    input_details: dict[str, Any] | None = None
    role_arn: str | None = None


class ExecutionSucceededEventDetails(WorkflowRunEventDetails):
    """Details for ExecutionSucceeded events."""

    output: str | None = None
    output_details: dict[str, Any] | None = None


class FailedEventDetails(WorkflowRunEventDetails):
    """Details for ExecutionFailed events."""

    error: str | None = None
    cause: str | None = None


class StateEnteredEventDetails(WorkflowRunEventDetails):
    """Details for StateEntered events."""

    name: str
    input: str | None = None
    input_details: dict[str, Any] | None = None


class StateExitedEventDetails(WorkflowRunEventDetails):
    """Details for StateExited events."""

    name: str
    output: str | None = None
    output_details: dict[str, Any] | None = None

    @model_validator(mode='before')
    @classmethod
    def munger(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        data['output_details'] = data.pop('outputDetails', None)

        return data


class TaskStateEnteredEventDetails(StateEnteredEventDetails):
    """Details for TaskStateEntered events."""

    resource: str | None = None


class TaskScheduledEventDetails(WorkflowRunEventDetails):
    """Details for TaskScheduled events."""

    resource_type: str
    resource: str
    region: str
    parameters: str
    timeout_in_seconds: int | None = None
    heartbeat_in_seconds: int | None = None

    @model_validator(mode='before')
    @classmethod
    def munger(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        data['heartbeat_in_seconds'] = data.pop('heartbeatInSeconds', None)
        data['timeout_in_seconds'] = data.pop('timeoutInSeconds', None)

        return data


class TaskStartedEventDetails(WorkflowRunEventDetails):
    """Details for TaskStarted events."""

    resource_type: str
    resource: str


class TaskSubmittedEventDetails(WorkflowRunEventDetails):
    """Details for TaskSubmitted events."""

    resource_type: str
    resource: str
    output: str
    output_details: HistoryEventExecutionDataDetails


class TaskStartFailedEventDetails(FailedEventDetails):
    """Details for TaskStarted events."""

    resource_type: str
    resource: str


def log_metadata_discriminator(data: dict[str, Any]) -> str:
    return 'lambda' if 'lambdaRequestId' in data else 'batch'


class TaskSucceededEventDetails(WorkflowRunEventDetails):
    """Details for TaskSucceeded events."""

    resource_type: str
    resource: str
    output: str | None = None
    output_details: dict[str, Any] | None = None
    log_metadata: (
        Annotated[BatchTaskLogParams, Tag('batch')]
        | Annotated[LambdaTaskLogParams, Tag('lambda')]
    ) = Field(
        discriminator=Discriminator(log_metadata_discriminator),
    )


class TaskFailedEventDetails(FailedEventDetails):
    """Details for TaskFailed events."""

    resource_type: str
    resource: str
    log_metadata: (
        Annotated[BatchTaskLogParams, Tag('batch')]
        | Annotated[LambdaTaskLogParams, Tag('lambda')]
    ) = Field(
        discriminator=Discriminator(log_metadata_discriminator),
    )


class TaskTimedOutEventDetails(FailedEventDetails):
    """Details for TaskTimedOut events."""

    resource_type: str
    resource: str
    error: str | None = None
    cause: str | None = None


class LambdaFunctionScheduledEventDetails(WorkflowRunEventDetails):
    """Details for LambdaFunctionScheduled events."""

    resource: str
    input: str | None = None
    input_details: dict[str, Any] | None = None
    timeout_in_seconds: int | None = None


class LambdaFunctionStartedEventDetails(WorkflowRunEventDetails):
    """Details for LambdaFunctionStarted events."""

    pass


class LambdaFunctionSucceededEventDetails(WorkflowRunEventDetails):
    """Details for LambdaFunctionSucceeded events."""

    output: str | None = None
    output_details: dict[str, Any] | None = None


class ActivityScheduledEventDetails(WorkflowRunEventDetails):
    resource: str
    heartbeat_in_seconds: int | None = None
    input: str | None = None
    input_details: HistoryEventExecutionDataDetails | None = None
    timeout_in_seconds: int | None = None

    @model_validator(mode='before')
    @classmethod
    def munger(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        if 'heartbeatInSeconds' in data:
            data['heartbeat_in_seconds'] = data.pop('heartbeatInSeconds')
        if 'timeoutInSeconds' in data:
            data['timeout_in_seconds'] = data.pop('timeoutInSeconds')

        return data


class ActivityStartedEventDetails(WorkflowRunEventDetails):
    worker_name: str | None = None

    @model_validator(mode='before')
    @classmethod
    def munger(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        data['worker_name'] = data.pop('workerName', None)
        return data


class ActivitySucceededEventDetails(WorkflowRunEventDetails):
    """Details for ActivitySucceeded events."""

    output: str | None = None
    output_details: dict[str, Any] | None = None


class WorkflowRunEventBase(BaseModel):
    """Model for AWS Step Functions WorkflowRunEvent records."""

    timestamp: datetime
    type: WorkflowRunEventType
    id: int
    previous_event_id: int | None = None

    @model_validator(mode='before')
    @classmethod
    def history_event_munger(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        data['previous_event_id'] = data.pop('previousEventId', None)

        return data


class TaskSucceeded(WorkflowRunEventBase):
    """Model for WorkflowRunEventType.TASK_SUCCEEDED Events."""

    type: Literal[WorkflowRunEventType.TASK_SUCCEEDED] = (
        WorkflowRunEventType.TASK_SUCCEEDED
    )
    taskSucceededEventDetails: TaskSucceededEventDetails  # noqa: N815

    @computed_field
    @cached_property
    def links(self) -> list[Link]:
        links = []
        if self.type is WorkflowRunEventType.TASK_SUCCEEDED:
            resource_type = self.taskSucceededEventDetails.resource_type
            log_params = (
                LambdaTaskLogParams(**dict(self.taskSucceededEventDetails.log_metadata))
                if resource_type == 'lambda'
                else BatchTaskLogParams(
                    **dict(self.taskSucceededEventDetails.log_metadata),
                )
            )

            links += [
                Link(
                    href=lambda request: request.url_for(
                        f'get_workflows_logs_{resource_type}',
                    ).include_query_params(
                        **log_params.model_dump(exclude_none=True, mode='json'),
                    ),
                    rel=f'workflows_logs_{resource_type}',
                    type='application/json',
                ),
            ]
        return links


class TaskFailed(WorkflowRunEventBase):
    """Model for WorkflowRunEventType.TASK_FAILED Events."""

    type: Literal[WorkflowRunEventType.TASK_FAILED] = WorkflowRunEventType.TASK_FAILED
    taskFailedEventDetails: TaskFailedEventDetails  # noqa: N815

    @computed_field
    @cached_property
    def links(self) -> list[Link]:
        links = []
        if self.type is WorkflowRunEventType.TASK_FAILED:
            resource_type = self.taskFailedEventDetails.resource_type
            log_params = (
                LambdaTaskLogParams(**dict(self.taskFailedEventDetails.log_metadata))
                if resource_type == 'lambda'
                else BatchTaskLogParams(
                    **dict(self.taskFailedEventDetails.log_metadata),
                )
            )

            links += [
                Link(
                    href=lambda request: request.url_for(
                        f'get_workflows_logs_{resource_type}',
                    ).include_query_params(
                        **log_params.model_dump(exclude_none=True, mode='json'),
                    ),
                    rel=f'workflows_logs_{resource_type}',
                    type='application/json',
                ),
            ]
        return links


class TaskStateEntered(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.TASK_STATE_ENTERED] = (
        WorkflowRunEventType.TASK_STATE_ENTERED
    )
    stateEnteredEventDetails: TaskStateEnteredEventDetails | None  # noqa: N815


class TaskStateExited(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.TASK_STATE_EXITED] = (
        WorkflowRunEventType.TASK_STATE_EXITED
    )
    stateExitedEventDetails: StateExitedEventDetails  # noqa: N815


class TaskStateAborted(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.TASK_STATE_ABORTED] = (
        WorkflowRunEventType.TASK_STATE_ABORTED
    )


class TaskSubmitFailed(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.TASK_SUBMIT_FAILED] = (
        WorkflowRunEventType.TASK_SUBMIT_FAILED
    )
    taskSubmitFailedEventDetails: TaskFailedEventDetails  # noqa: N815


class TaskScheduled(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.TASK_SCHEDULED] = (
        WorkflowRunEventType.TASK_SCHEDULED
    )
    taskScheduledEventDetails: TaskScheduledEventDetails  # noqa: N815


class TaskStarted(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.TASK_STARTED] = WorkflowRunEventType.TASK_STARTED
    taskStartedEventDetails: TaskStartedEventDetails  # noqa: N815


class TaskStartFailed(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.TASK_START_FAILED] = (
        WorkflowRunEventType.TASK_START_FAILED
    )
    taskStartFailedEventDetails: TaskStartFailedEventDetails  # noqa: N815


class TaskSubmitted(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.TASK_SUBMITTED] = (
        WorkflowRunEventType.TASK_SUBMITTED
    )
    taskSubmittedEventDetails: TaskSubmittedEventDetails  # noqa: N815


class TaskTimedOut(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.TASK_TIMED_OUT] = (
        WorkflowRunEventType.TASK_TIMED_OUT
    )
    taskTimedOutEventDetails: TaskFailedEventDetails  # noqa: N815


class ExecutionStarted(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.EXECUTION_STARTED] = (
        WorkflowRunEventType.EXECUTION_STARTED
    )
    executionStartedEventDetails: ExecutionStartedEventDetails  # noqa: N815


class ExecutionSucceeded(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.EXECUTION_SUCCEEDED] = (
        WorkflowRunEventType.EXECUTION_SUCCEEDED
    )
    executionSucceededEventDetails: ExecutionSucceededEventDetails  # noqa: N815


class ExecutionFailed(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.EXECUTION_FAILED] = (
        WorkflowRunEventType.EXECUTION_FAILED
    )
    executionFailedEventDetails: FailedEventDetails  # noqa: N815


class ExecutionTimedOut(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.EXECUTION_TIMED_OUT] = (
        WorkflowRunEventType.EXECUTION_TIMED_OUT
    )
    executionTimedOutEventDetails: FailedEventDetails  # noqa: N815


class ExecutionAborted(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.EXECUTION_ABORTED] = (
        WorkflowRunEventType.EXECUTION_ABORTED
    )
    executionAbortedEventDetails: FailedEventDetails  # noqa: N815


class ExecutionRedriven(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.EXECUTION_REDRIVEN] = (
        WorkflowRunEventType.EXECUTION_REDRIVEN
    )
    executionRedrivenEventDetails: ExecutionRedrivenEventDetails  # noqa: N815


class StateEnteredEvent(WorkflowRunEventBase):
    stateEnteredEventDetails: StateEnteredEventDetails  # noqa: N815


class ChoiceStateEntered(StateEnteredEvent):
    type: Literal[WorkflowRunEventType.CHOICE_STATE_ENTERED] = (
        WorkflowRunEventType.CHOICE_STATE_ENTERED
    )


class FailStateEntered(StateEnteredEvent):
    type: Literal[WorkflowRunEventType.FAIL_STATE_ENTERED] = (
        WorkflowRunEventType.FAIL_STATE_ENTERED
    )


class MapStateEntered(StateEnteredEvent):
    type: Literal[WorkflowRunEventType.MAP_STATE_ENTERED] = (
        WorkflowRunEventType.MAP_STATE_ENTERED
    )


class ParallelStateEntered(StateEnteredEvent):
    type: Literal[WorkflowRunEventType.PARALLEL_STATE_ENTERED] = (
        WorkflowRunEventType.PARALLEL_STATE_ENTERED
    )


class PassStateEntered(StateEnteredEvent):
    type: Literal[WorkflowRunEventType.PASS_STATE_ENTERED] = (
        WorkflowRunEventType.PASS_STATE_ENTERED
    )


class SucceedStateEntered(StateEnteredEvent):
    type: Literal[WorkflowRunEventType.SUCCEED_STATE_ENTERED] = (
        WorkflowRunEventType.SUCCEED_STATE_ENTERED
    )


class WaitStateEntered(StateEnteredEvent):
    type: Literal[WorkflowRunEventType.WAIT_STATE_ENTERED] = (
        WorkflowRunEventType.WAIT_STATE_ENTERED
    )


class StateExited(WorkflowRunEventBase):
    stateExitedEventDetails: StateExitedEventDetails  # noqa: N815


class ChoiceStateExited(StateExited):
    type: Literal[WorkflowRunEventType.CHOICE_STATE_EXITED] = (
        WorkflowRunEventType.CHOICE_STATE_EXITED
    )


class MapStateExited(StateExited):
    type: Literal[WorkflowRunEventType.MAP_STATE_EXITED] = (
        WorkflowRunEventType.MAP_STATE_EXITED
    )


class MapStateFailed(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.MAP_STATE_FAILED] = (
        WorkflowRunEventType.MAP_STATE_FAILED
    )


class MapStateStarted(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.MAP_STATE_STARTED] = (
        WorkflowRunEventType.MAP_STATE_STARTED
    )
    mapStateStartedEventDetails: MapStateStartedEventDetails | None = None  # noqa: N815


class MapStateSucceeded(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.MAP_STATE_SUCCEEDED] = (
        WorkflowRunEventType.MAP_STATE_SUCCEEDED
    )


class MapStateAborted(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.MAP_STATE_ABORTED] = (
        WorkflowRunEventType.MAP_STATE_ABORTED
    )


class ParallelStateExited(StateExited):
    type: Literal[WorkflowRunEventType.PARALLEL_STATE_EXITED] = (
        WorkflowRunEventType.PARALLEL_STATE_EXITED
    )


class PassStateExited(StateExited):
    type: Literal[WorkflowRunEventType.PASS_STATE_EXITED] = (
        WorkflowRunEventType.PASS_STATE_EXITED
    )


class SucceedStateExited(StateExited):
    type: Literal[WorkflowRunEventType.SUCCEED_STATE_EXITED] = (
        WorkflowRunEventType.SUCCEED_STATE_EXITED
    )


class WaitStateExited(StateExited):
    type: Literal[WorkflowRunEventType.WAIT_STATE_EXITED] = (
        WorkflowRunEventType.WAIT_STATE_EXITED
    )


class WaitStateAborted(StateExited):
    type: Literal[WorkflowRunEventType.WAIT_STATE_ABORTED] = (
        WorkflowRunEventType.WAIT_STATE_ABORTED
    )


class ParallelStateAborted(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.PARALLEL_STATE_ABORTED] = (
        WorkflowRunEventType.PARALLEL_STATE_ABORTED
    )


class ParallelStateFailed(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.PARALLEL_STATE_FAILED] = (
        WorkflowRunEventType.PARALLEL_STATE_FAILED
    )


class ParallelStateStarted(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.PARALLEL_STATE_STARTED] = (
        WorkflowRunEventType.PARALLEL_STATE_STARTED
    )


class ParallelStateSucceeded(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.PARALLEL_STATE_SUCCEEDED] = (
        WorkflowRunEventType.PARALLEL_STATE_SUCCEEDED
    )


class LambdaFunctionScheduled(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.LAMBDA_FUNCTION_SCHEDULED] = (
        WorkflowRunEventType.LAMBDA_FUNCTION_SCHEDULED
    )
    lambdaFunctionScheduledEventDetails: LambdaFunctionScheduledEventDetails  # noqa: N815


class LambdaFunctionStarted(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.LAMBDA_FUNCTION_STARTED] = (
        WorkflowRunEventType.LAMBDA_FUNCTION_STARTED
    )
    lambdaFunctionStartedEventDetails: LambdaFunctionStartedEventDetails  # noqa: N815


class LambdaFunctionSucceeded(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.LAMBDA_FUNCTION_SUCCEEDED] = (
        WorkflowRunEventType.LAMBDA_FUNCTION_SUCCEEDED
    )
    lambdaFunctionSucceededEventDetails: LambdaFunctionSucceededEventDetails  # noqa: N815


class LambdaFunctionFailed(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.LAMBDA_FUNCTION_FAILED] = (
        WorkflowRunEventType.LAMBDA_FUNCTION_FAILED
    )
    lambdaFunctionFailedEventDetails: FailedEventDetails  # noqa: N815


class LambdaFunctionTimedOut(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.LAMBDA_FUNCTION_TIMED_OUT] = (
        WorkflowRunEventType.LAMBDA_FUNCTION_TIMED_OUT
    )
    lambdaFunctionTimedOutEventDetails: FailedEventDetails  # noqa: N815


class LambdaFunctionScheduleFailed(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.LAMBDA_FUNCTION_SCHEDULE_FAILED] = (
        WorkflowRunEventType.LAMBDA_FUNCTION_SCHEDULE_FAILED
    )
    lambdaFunctionScheduleFailedEventDetails: FailedEventDetails  # noqa: N815


class LambdaFunctionStartFailed(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.LAMBDA_FUNCTION_START_FAILED] = (
        WorkflowRunEventType.LAMBDA_FUNCTION_START_FAILED
    )
    lambdaFunctionStartFailedEventDetails: FailedEventDetails  # noqa: N815


class ActivityFailed(WorkflowRunEventBase):
    type: Literal[WorkflowRunEventType.ACTIVITY_FAILED] = (
        WorkflowRunEventType.ACTIVITY_FAILED
    )
    activityFailedEventDetails: FailedEventDetails  # noqa: N815


class ActivityScheduled(WorkflowRunEventDetails):
    type: Literal[WorkflowRunEventType.ACTIVITY_SCHEDULED] = (
        WorkflowRunEventType.ACTIVITY_SCHEDULED
    )
    activityScheduledEventDetails: ActivityScheduledEventDetails | None = None  # noqa: N815


class ActivityScheduleFailed(WorkflowRunEventDetails):
    type: Literal[WorkflowRunEventType.ACTIVITY_SCHEDULE_FAILED] = (
        WorkflowRunEventType.ACTIVITY_SCHEDULE_FAILED
    )
    activitySchedulFailedEventDetails: FailedEventDetails | None = None  # noqa: N815


class ActivityStarted(WorkflowRunEventDetails):
    type: Literal[WorkflowRunEventType.ACTIVITY_STARTED] = (
        WorkflowRunEventType.ACTIVITY_STARTED
    )
    activityStartedEventDetails: ActivityStartedEventDetails | None = None  # noqa: N815


class ActivitySucceeded(WorkflowRunEventDetails):
    type: Literal[WorkflowRunEventType.ACTIVITY_SUCCEEDED] = (
        WorkflowRunEventType.ACTIVITY_SUCCEEDED
    )
    activitySucceededEventDetails: ActivitySucceededEventDetails | None = None  # noqa: N815


class ActivityTimedOut(WorkflowRunEventDetails):
    type: Literal[WorkflowRunEventType.ACTIVITY_TIMED_OUT] = (
        WorkflowRunEventType.ACTIVITY_TIMED_OUT
    )
    activityTimedOutEventDetails: FailedEventDetails | None = None  # noqa: N815


WorkflowRunEvent = Annotated[
    (
        ActivityFailed
        | ActivityScheduled
        | ActivityScheduleFailed
        | ActivityStarted
        | ActivitySucceeded
        | ActivityTimedOut
        | ChoiceStateEntered
        | ChoiceStateExited
        | ExecutionAborted
        | ExecutionFailed
        | ExecutionStarted
        | ExecutionSucceeded
        | ExecutionTimedOut
        | ExecutionRedriven
        | FailStateEntered
        | LambdaFunctionFailed
        | LambdaFunctionScheduled
        | LambdaFunctionScheduleFailed
        | LambdaFunctionStarted
        | LambdaFunctionStartFailed
        | LambdaFunctionSucceeded
        | LambdaFunctionTimedOut
        | MapStateAborted
        | MapStateEntered
        | MapStateExited
        | MapStateFailed
        | MapStateStarted
        | MapStateSucceeded
        | ParallelStateAborted
        | ParallelStateEntered
        | ParallelStateExited
        | ParallelStateFailed
        | ParallelStateStarted
        | ParallelStateSucceeded
        | PassStateEntered
        | PassStateExited
        | SucceedStateEntered
        | SucceedStateExited
        | TaskFailed
        | TaskScheduled
        | TaskStarted
        | TaskStartFailed
        | TaskStateAborted
        | TaskStateEntered
        | TaskStateExited
        | TaskSubmitFailed
        | TaskSubmitted
        | TaskSucceeded
        | TaskTimedOut
        | WaitStateAborted
        | WaitStateEntered
        | WaitStateExited
        # | MapIterationAborted
        # | MapIterationFailed
        # | MapIterationStarted
        # | MapIterationSucceeded
        # | MapRunAborted
        # | MapRunFailed
        # | MapRunStarted
        # | MapRunSucceeded
        # | MapRunRedriven
        # | EvaluationFailed
    ),
    Discriminator('type'),
]


class WorkflowRunEvents(BaseModel):
    events: list[WorkflowRunEvent]

    @model_validator(mode='before')
    @classmethod
    def add_task_logs_links(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        try:
            # TODO: need to add links to logMetadata
            #   - if we model events then this becomes easier
            return parse_log_metadata(data)
        except Exception as e:
            raise ValueError from e

    @computed_field
    @cached_property
    def links(self) -> list[Link]:
        return [
            Link.root_link(),
            Link.self_link(),
            # TODO: link to run
        ]
