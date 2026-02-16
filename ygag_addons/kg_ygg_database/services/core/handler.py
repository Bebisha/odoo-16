class IHandler:
    """Interface for the handler class.

    The `sync` function will be the entrypoint to the task which
    are mapped to the lines. This will be the base class for all
    other service handlers. Register the lines inside the TASKS list.
    """
    TASKS = []

    def sync(self, config, is_auto=False):
        task_mapping = {task.TABLE_NAME: task for task in self.TASKS}
        for line in config.ygg_config_lines:
            try:
                task = task_mapping[line.ygg_table_id.name](
                    config=config,
                    line=line,
                    is_auto=is_auto
                )
            except KeyError:
                continue
            task.run()
