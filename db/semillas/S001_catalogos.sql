-- S001 · Semillas de catalogos cerrados. Todos los valores salen de los datos del proyecto (DENUE Enriquecido) o de su documentacion;
-- ninguno se inventa. Los supuestos estan marcados en el COMMENT de la columna correspondiente.
INSERT INTO cat.tier (tier_id, nombre) VALUES
 (0,'OEM (codigo tecnico)'), (1,'Tier 1'), (2,'Tier 2'), (3,'Tier 3'), (9,'Sin informacion');

INSERT INTO cat.estrato (estrato_id, descripcion, personal_min, personal_max, punto_medio_supuesto) VALUES
 (1,'0 a 5 personas',     0,   5,    2.5),
 (2,'6 a 10 personas',    6,   10,   8),
 (3,'11 a 30 personas',   11,  30,   20.5),
 (4,'31 a 50 personas',   31,  50,   40.5),
 (5,'51 a 100 personas',  51,  100,  75.5),
 (6,'101 a 250 personas', 101, 250,  175.5),
 (7,'251 y más personas', 251, NULL, 400);

INSERT INTO cat.industria_agrupada (codigo, descripcion) VALUES
 ('IA','Industria Automotriz'), ('IE','Industria Electrónica'), ('IElect','Industria Eléctrica'), ('Serv. SEIT','Servicios SEIT'),
 ('1','IA + IE'), ('2','IA + IE + IElect'), ('3','IA + IElect'), ('4','IE + IElect'), ('5','IE + Serv.SEIT'),
 ('6','IE + IElect + Serv.SEIT'), ('7','IA + Serv.SEIT'), ('8','IE + IA + Serv.SEIT'), ('9','IA + IE + IElect + Serv.SEIT');

INSERT INTO cat.nivel_institucional (codigo, descripcion, orden, score_min, score_max) VALUES
 ('NUCLEO_CONFIRMADO','Respaldo institucional alto (score 5-6)',1,5,6),
 ('PROBABLE',         'Respaldo institucional probable (score 3-4)',2,3,4),
 ('INDETERMINADO',    'Respaldo institucional indeterminado (score 1-2)',3,1,2),
 ('SIN_REGISTRO_INST','Sin registro institucional (score 0)',4,0,0);
