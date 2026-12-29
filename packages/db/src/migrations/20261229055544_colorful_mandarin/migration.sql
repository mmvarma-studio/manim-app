CREATE TABLE `batch_job` (
	`id` text PRIMARY KEY,
	`owner_id` text NOT NULL,
	`name` text NOT NULL,
	`preset_json` text DEFAULT '{}' NOT NULL,
	`naming_template` text DEFAULT '{index}_{slug}' NOT NULL,
	`concurrency` integer DEFAULT 1 NOT NULL,
	`status` text DEFAULT 'queued' NOT NULL,
	`total_items` integer DEFAULT 0 NOT NULL,
	`completed_items` integer DEFAULT 0 NOT NULL,
	`failed_items` integer DEFAULT 0 NOT NULL,
	`created_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	`updated_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	CONSTRAINT `fk_batch_job_owner_id_user_id_fk` FOREIGN KEY (`owner_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
);
--> statement-breakpoint
CREATE TABLE `character_preset` (
	`id` text PRIMARY KEY,
	`owner_id` text NOT NULL,
	`name` text NOT NULL,
	`description` text DEFAULT '' NOT NULL,
	`rig_json` text NOT NULL,
	`poses_json` text DEFAULT '[]' NOT NULL,
	`expressions_json` text DEFAULT '[]' NOT NULL,
	`is_built_in` integer DEFAULT false NOT NULL,
	`created_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	`updated_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	CONSTRAINT `fk_character_preset_owner_id_user_id_fk` FOREIGN KEY (`owner_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
);
--> statement-breakpoint
CREATE TABLE `media_asset` (
	`id` text PRIMARY KEY,
	`owner_id` text NOT NULL,
	`kind` text NOT NULL,
	`name` text NOT NULL,
	`mime_type` text NOT NULL,
	`size_bytes` integer DEFAULT 0 NOT NULL,
	`checksum_sha256` text DEFAULT '' NOT NULL,
	`storage_kind` text DEFAULT 'local' NOT NULL,
	`storage_key` text NOT NULL,
	`tags_json` text DEFAULT '[]' NOT NULL,
	`metadata_json` text DEFAULT '{}' NOT NULL,
	`created_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	CONSTRAINT `fk_media_asset_owner_id_user_id_fk` FOREIGN KEY (`owner_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
);
--> statement-breakpoint
CREATE TABLE `media_collection` (
	`id` text PRIMARY KEY,
	`owner_id` text NOT NULL,
	`name` text NOT NULL,
	`created_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	CONSTRAINT `fk_media_collection_owner_id_user_id_fk` FOREIGN KEY (`owner_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
);
--> statement-breakpoint
CREATE TABLE `media_collection_item` (
	`id` text PRIMARY KEY,
	`collection_id` text NOT NULL,
	`asset_id` text NOT NULL,
	CONSTRAINT `fk_media_collection_item_collection_id_media_collection_id_fk` FOREIGN KEY (`collection_id`) REFERENCES `media_collection`(`id`) ON DELETE CASCADE,
	CONSTRAINT `fk_media_collection_item_asset_id_media_asset_id_fk` FOREIGN KEY (`asset_id`) REFERENCES `media_asset`(`id`) ON DELETE CASCADE
);
--> statement-breakpoint
CREATE TABLE `performance_sample` (
	`id` text PRIMARY KEY,
	`job_id` text,
	`backend` text DEFAULT 'local' NOT NULL,
	`preset` text DEFAULT '1080p30' NOT NULL,
	`scene_count` integer DEFAULT 1 NOT NULL,
	`duration_sec` real DEFAULT 0 NOT NULL,
	`render_time_sec` real DEFAULT 0 NOT NULL,
	`peak_ram_mb` real DEFAULT 0 NOT NULL,
	`avg_cpu_pct` real DEFAULT 0 NOT NULL,
	`avg_fps` real DEFAULT 0 NOT NULL,
	`created_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
);
--> statement-breakpoint
CREATE TABLE `plugin_record` (
	`id` text PRIMARY KEY,
	`name` text NOT NULL,
	`version` text NOT NULL,
	`kind` text NOT NULL,
	`manifest_json` text NOT NULL,
	`permissions_json` text DEFAULT '[]' NOT NULL,
	`sha256` text NOT NULL,
	`enabled` integer DEFAULT false NOT NULL,
	`approved_at` integer,
	`last_error` text,
	`installed_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
);
--> statement-breakpoint
CREATE TABLE `project` (
	`id` text PRIMARY KEY,
	`owner_id` text NOT NULL,
	`folder_id` text,
	`title` text NOT NULL,
	`description` text DEFAULT '' NOT NULL,
	`prompt` text DEFAULT '' NOT NULL,
	`category` text DEFAULT 'general' NOT NULL,
	`tags_json` text DEFAULT '[]' NOT NULL,
	`is_favorite` integer DEFAULT false NOT NULL,
	`language` text DEFAULT 'en' NOT NULL,
	`style` text DEFAULT 'educational_cartoon' NOT NULL,
	`environment` text DEFAULT 'clean_math' NOT NULL,
	`dsl_json` text NOT NULL,
	`active_version` integer DEFAULT 1 NOT NULL,
	`is_deleted` integer DEFAULT false NOT NULL,
	`created_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	`updated_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	CONSTRAINT `fk_project_owner_id_user_id_fk` FOREIGN KEY (`owner_id`) REFERENCES `user`(`id`) ON DELETE CASCADE,
	CONSTRAINT `fk_project_folder_id_project_folder_id_fk` FOREIGN KEY (`folder_id`) REFERENCES `project_folder`(`id`) ON DELETE SET NULL
);
--> statement-breakpoint
CREATE TABLE `project_folder` (
	`id` text PRIMARY KEY,
	`owner_id` text NOT NULL,
	`name` text NOT NULL,
	`color` text DEFAULT '#3B82F6' NOT NULL,
	`parent_id` text,
	`created_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	CONSTRAINT `fk_project_folder_owner_id_user_id_fk` FOREIGN KEY (`owner_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
);
--> statement-breakpoint
CREATE TABLE `project_version` (
	`id` text PRIMARY KEY,
	`project_id` text NOT NULL,
	`version_num` integer NOT NULL,
	`label` text DEFAULT 'Autosave' NOT NULL,
	`dsl_json` text NOT NULL,
	`created_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	CONSTRAINT `fk_project_version_project_id_project_id_fk` FOREIGN KEY (`project_id`) REFERENCES `project`(`id`) ON DELETE CASCADE
);
--> statement-breakpoint
CREATE TABLE `render_queue_job` (
	`id` text PRIMARY KEY,
	`owner_id` text NOT NULL,
	`project_id` text,
	`batch_id` text,
	`job_kind` text DEFAULT 'render' NOT NULL,
	`priority` integer DEFAULT 10 NOT NULL,
	`status` text DEFAULT 'queued' NOT NULL,
	`progress` integer DEFAULT 0 NOT NULL,
	`attempts` integer DEFAULT 0 NOT NULL,
	`max_attempts` integer DEFAULT 3 NOT NULL,
	`worker_id` text,
	`lease_expires_at` integer,
	`heartbeat_at` integer,
	`cancel_requested` integer DEFAULT false NOT NULL,
	`output_name` text DEFAULT 'render.mp4' NOT NULL,
	`payload_json` text NOT NULL,
	`result_json` text,
	`error_code` text,
	`error_message` text,
	`peak_ram_mb` real,
	`render_speed_fps` real,
	`started_at` integer,
	`completed_at` integer,
	`created_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	`updated_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	CONSTRAINT `fk_render_queue_job_owner_id_user_id_fk` FOREIGN KEY (`owner_id`) REFERENCES `user`(`id`) ON DELETE CASCADE,
	CONSTRAINT `fk_render_queue_job_project_id_project_id_fk` FOREIGN KEY (`project_id`) REFERENCES `project`(`id`) ON DELETE SET NULL,
	CONSTRAINT `fk_render_queue_job_batch_id_batch_job_id_fk` FOREIGN KEY (`batch_id`) REFERENCES `batch_job`(`id`) ON DELETE SET NULL
);
--> statement-breakpoint
CREATE TABLE `scene_record` (
	`id` text PRIMARY KEY,
	`project_id` text NOT NULL,
	`scene_index` integer NOT NULL,
	`title` text NOT NULL,
	`engine` text DEFAULT 'auto' NOT NULL,
	`content_hash` text DEFAULT '' NOT NULL,
	`status` text DEFAULT 'pending' NOT NULL,
	`duration_sec` real DEFAULT 3 NOT NULL,
	`cached_video_key` text,
	`thumbnail_key` text,
	`last_error_json` text,
	`updated_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	CONSTRAINT `fk_scene_record_project_id_project_id_fk` FOREIGN KEY (`project_id`) REFERENCES `project`(`id`) ON DELETE CASCADE
);
--> statement-breakpoint
CREATE TABLE `user_preference` (
	`owner_id` text PRIMARY KEY,
	`ui_language` text DEFAULT 'en' NOT NULL,
	`theme` text DEFAULT 'light' NOT NULL,
	`workspace_mode` text DEFAULT 'beginner' NOT NULL,
	`low_memory_mode` integer DEFAULT true NOT NULL,
	`preferred_backend` text DEFAULT 'local' NOT NULL,
	`local_lock_hash` text,
	`updated_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	CONSTRAINT `fk_user_preference_owner_id_user_id_fk` FOREIGN KEY (`owner_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
);
--> statement-breakpoint
CREATE TABLE `workspace_layout` (
	`id` text PRIMARY KEY,
	`owner_id` text NOT NULL,
	`name` text NOT NULL,
	`layout_json` text NOT NULL,
	`is_default` integer DEFAULT false NOT NULL,
	`updated_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL,
	CONSTRAINT `fk_workspace_layout_owner_id_user_id_fk` FOREIGN KEY (`owner_id`) REFERENCES `user`(`id`) ON DELETE CASCADE
);
--> statement-breakpoint
CREATE INDEX `batch_job_owner_idx` ON `batch_job` (`owner_id`);--> statement-breakpoint
CREATE INDEX `character_preset_owner_idx` ON `character_preset` (`owner_id`);--> statement-breakpoint
CREATE INDEX `media_asset_owner_idx` ON `media_asset` (`owner_id`);--> statement-breakpoint
CREATE INDEX `media_asset_kind_idx` ON `media_asset` (`kind`);--> statement-breakpoint
CREATE INDEX `media_collection_item_col_idx` ON `media_collection_item` (`collection_id`);--> statement-breakpoint
CREATE INDEX `performance_sample_created_idx` ON `performance_sample` (`created_at`);--> statement-breakpoint
CREATE INDEX `project_owner_idx` ON `project` (`owner_id`);--> statement-breakpoint
CREATE INDEX `project_folder_idx` ON `project` (`folder_id`);--> statement-breakpoint
CREATE INDEX `project_category_idx` ON `project` (`category`);--> statement-breakpoint
CREATE INDEX `project_folder_owner_idx` ON `project_folder` (`owner_id`);--> statement-breakpoint
CREATE INDEX `project_version_project_idx` ON `project_version` (`project_id`);--> statement-breakpoint
CREATE INDEX `render_queue_job_status_idx` ON `render_queue_job` (`status`,`priority`);--> statement-breakpoint
CREATE INDEX `render_queue_job_batch_idx` ON `render_queue_job` (`batch_id`);--> statement-breakpoint
CREATE INDEX `render_queue_job_owner_idx` ON `render_queue_job` (`owner_id`);--> statement-breakpoint
CREATE INDEX `render_queue_job_lease_idx` ON `render_queue_job` (`lease_expires_at`);--> statement-breakpoint
CREATE INDEX `scene_record_project_idx` ON `scene_record` (`project_id`);