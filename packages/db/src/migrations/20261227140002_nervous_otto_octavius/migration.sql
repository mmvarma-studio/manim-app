CREATE TABLE `renderer_config` (
	`id` text PRIMARY KEY,
	`url` text NOT NULL,
	`updated_at` integer DEFAULT (cast(unixepoch('subsecond') * 1000 as integer)) NOT NULL
);
