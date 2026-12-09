"""Minimal standalone Power Automate flow built with power-flowkit."""

from flowkit import (
    Flow,
    catch,
    chain,
    condition,
    dataverse,
    foreach,
    init_variable,
    recurrence,
    send_email,
    terminate_with_list,
)

PROBLEMS = "Problems"
TASK = "items('For_each_overdue_task')"

flow = Flow(
    name="Overdue task reminder",
    name_fr="Rappel des tâches en retard",
    key="OverdueTasks",
    description="Emails the owner of every open task that is past due.",
    trigger=recurrence(
        "Week",
        1,
        hours=[7],
        minutes=[0],
        week_days=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
    ),
    actions=chain(
        {
            "Initialize_Problems": init_variable(PROBLEMS, "array"),
            "List_overdue_tasks": dataverse(
                "ListRecords",
                {
                    "entityName": "tasks",
                    "$select": "activityid,subject,scheduledend",
                    "$filter": "statecode eq 0 and scheduledend lt @{utcNow()}",
                    "$expand": "owninguser($select=internalemailaddress,fullname)",
                },
            ),
            "For_each_overdue_task": foreach(
                "@outputs('List_overdue_tasks')?['body/value']",
                chain(
                    {
                        "Send_reminder": send_email(
                            to=f"@{TASK}?['owninguser']?['internalemailaddress']",
                            subject=f"Overdue: @{{{TASK}?['subject']}}",
                            body=(
                                f"<p>Hello @{{{TASK}?['owninguser']?['fullname']}},</p>"
                                f"<p>Task <b>@{{{TASK}?['subject']}}</b> was due on "
                                f"@{{formatDateTime({TASK}?['scheduledend'], 'yyyy-MM-dd')}}.</p>"
                            ),
                        ),
                        **catch("Send_reminder", PROBLEMS, f"Task @{{{TASK}?['activityid']}}: "),
                    }
                ),
                concurrency=1,
            ),
            "If_any_problems": condition(
                {"and": [{"greater": [f"@length(variables('{PROBLEMS}'))", 0]}]},
                then=terminate_with_list(PROBLEMS, "RemindersFailed"),
            ),
        }
    ),
)
