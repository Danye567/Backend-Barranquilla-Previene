-- Reaplica la ubicacion aproximada de los datos sinteticos de Campo Alegre.
-- Coordenadas transformadas dentro del limite oficial POT (CC BY-SA 4.0).
-- Idempotente; preserva hogares, puntajes, visitas y el resto de los datos.
SET NAMES utf8mb4;
START TRANSACTION;
DROP TEMPORARY TABLE IF EXISTS _fix_campo_alegre_inmuebles;
DROP TEMPORARY TABLE IF EXISTS _fix_campo_alegre_eventos;
CREATE TEMPORARY TABLE _fix_campo_alegre_inmuebles (id_inmueble VARCHAR(12) PRIMARY KEY, latitud DECIMAL(9,6) NOT NULL, longitud DECIMAL(9,6) NOT NULL) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
INSERT INTO _fix_campo_alegre_inmuebles (id_inmueble, latitud, longitud) VALUES
  ('INM-00481', 10.987758, -74.831573),
  ('INM-00482', 10.988305, -74.829876),
  ('INM-00483', 10.988072, -74.830520),
  ('INM-00484', 10.988307, -74.831311),
  ('INM-00485', 10.987421, -74.831998),
  ('INM-00486', 10.988219, -74.831087),
  ('INM-00487', 10.987904, -74.830579),
  ('INM-00488', 10.988468, -74.830249),
  ('INM-00489', 10.988465, -74.831125),
  ('INM-00490', 10.988558, -74.830905),
  ('INM-00491', 10.986780, -74.830686),
  ('INM-00492', 10.988030, -74.829615),
  ('INM-00493', 10.987954, -74.830840),
  ('INM-00494', 10.988191, -74.830485),
  ('INM-00495', 10.988867, -74.830255),
  ('INM-00496', 10.988413, -74.829763),
  ('INM-00497', 10.987329, -74.832273),
  ('INM-00498', 10.987721, -74.832020),
  ('INM-00499', 10.987904, -74.830865),
  ('INM-00500', 10.987249, -74.829937),
  ('INM-00501', 10.988935, -74.830418),
  ('INM-00502', 10.988539, -74.830694),
  ('INM-00503', 10.987737, -74.829509),
  ('INM-00504', 10.987766, -74.831256),
  ('INM-00505', 10.988538, -74.829729),
  ('INM-00506', 10.987306, -74.830774),
  ('INM-00507', 10.988538, -74.830938),
  ('INM-00508', 10.987350, -74.830784),
  ('INM-00509', 10.987236, -74.830936),
  ('INM-00510', 10.987770, -74.831324),
  ('INM-00511', 10.986750, -74.830412),
  ('INM-00512', 10.986939, -74.831616),
  ('INM-00513', 10.988020, -74.829788),
  ('INM-00514', 10.987050, -74.831864),
  ('INM-00515', 10.987375, -74.829815),
  ('INM-00516', 10.987507, -74.831866),
  ('INM-00517', 10.987468, -74.830977),
  ('INM-00518', 10.988612, -74.829867),
  ('INM-00519', 10.988142, -74.829573),
  ('INM-00520', 10.987839, -74.830167),
  ('INM-00521', 10.987314, -74.830377),
  ('INM-00522', 10.987511, -74.830595),
  ('INM-00523', 10.988575, -74.830607),
  ('INM-00524', 10.987896, -74.831292),
  ('INM-00525', 10.988444, -74.829690),
  ('INM-00526', 10.988568, -74.830376),
  ('INM-00527', 10.988387, -74.831902),
  ('INM-00528', 10.987651, -74.830320),
  ('INM-00529', 10.987932, -74.830616),
  ('INM-00530', 10.987936, -74.831637),
  ('INM-00531', 10.986898, -74.831004),
  ('INM-00532', 10.987342, -74.831505),
  ('INM-00533', 10.988431, -74.830789),
  ('INM-00534', 10.987839, -74.832150),
  ('INM-00535', 10.987881, -74.831287),
  ('INM-00536', 10.988454, -74.832075),
  ('INM-00537', 10.988205, -74.832082),
  ('INM-00538', 10.987821, -74.829606),
  ('INM-00539', 10.987694, -74.830649),
  ('INM-00540', 10.987969, -74.830194),
  ('INM-00541', 10.987690, -74.831888),
  ('INM-00542', 10.988136, -74.830959),
  ('INM-00543', 10.987315, -74.831630),
  ('INM-00544', 10.987873, -74.830677),
  ('INM-00545', 10.988798, -74.831442),
  ('INM-00546', 10.988349, -74.829667),
  ('INM-00547', 10.988293, -74.831024),
  ('INM-00548', 10.987748, -74.831431),
  ('INM-00549', 10.987345, -74.830268),
  ('INM-00550', 10.987950, -74.831317);
CREATE TEMPORARY TABLE _fix_campo_alegre_eventos (id_evento VARCHAR(12) PRIMARY KEY, latitud DECIMAL(9,6) NOT NULL, longitud DECIMAL(9,6) NOT NULL) DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
INSERT INTO _fix_campo_alegre_eventos (id_evento, latitud, longitud) VALUES
  ('EVT-0095', 10.987871, -74.830935),
  ('EVT-0136', 10.988067, -74.830724),
  ('EVT-0069', 10.987428, -74.831105),
  ('EVT-0067', 10.988266, -74.831130),
  ('EVT-0114', 10.988267, -74.830700),
  ('EVT-0039', 10.987755, -74.830606),
  ('EVT-0066', 10.988168, -74.830931),
  ('EVT-0054', 10.987637, -74.830578),
  ('EVT-0074', 10.988143, -74.830747),
  ('EVT-0132', 10.987636, -74.831340);
UPDATE zonas SET localidad = 'Norte-Centro Histórico', fuente = 'Ladera Campo Alegre' WHERE id_zona = 'ZD-01';
UPDATE inmuebles i JOIN _fix_campo_alegre_inmuebles f ON f.id_inmueble = i.id_inmueble SET i.localidad = 'Norte-Centro Histórico', i.fuente_amenaza = 'Ladera Campo Alegre', i.latitud = f.latitud, i.longitud = f.longitud WHERE i.id_zona = 'ZD-01' AND UPPER(i.barrio) = 'CAMPO ALEGRE';
UPDATE eventos e JOIN _fix_campo_alegre_eventos f ON f.id_evento = e.id_evento SET e.latitud = f.latitud, e.longitud = f.longitud WHERE e.id_zona = 'ZD-01' AND UPPER(e.barrio) = 'CAMPO ALEGRE';
-- Keep XAMPP staging tables synchronized when restoring the full XAMPP dump.
SET @fix_sql = IF((SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name = 'tmp_inmuebles') > 0, 'UPDATE tmp_inmuebles i JOIN _fix_campo_alegre_inmuebles f ON f.id_inmueble = i.id_inmueble SET i.localidad = ''Norte-Centro Histórico'', i.fuente_amenaza = ''Ladera Campo Alegre'', i.latitud = f.latitud, i.longitud = f.longitud', 'SELECT 1');
PREPARE fix_stmt FROM @fix_sql;
EXECUTE fix_stmt;
DEALLOCATE PREPARE fix_stmt;
SET @fix_sql = IF((SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name = 'tmp_eventos') > 0, 'UPDATE tmp_eventos e JOIN _fix_campo_alegre_eventos f ON f.id_evento = e.id_evento SET e.latitud = f.latitud, e.longitud = f.longitud', 'SELECT 1');
PREPARE fix_stmt FROM @fix_sql;
EXECUTE fix_stmt;
DEALLOCATE PREPARE fix_stmt;
DROP TEMPORARY TABLE _fix_campo_alegre_inmuebles;
DROP TEMPORARY TABLE _fix_campo_alegre_eventos;
COMMIT;

SELECT COUNT(*) AS inmuebles_campo_alegre_actualizados FROM inmuebles WHERE id_zona = 'ZD-01' AND UPPER(barrio) = 'CAMPO ALEGRE' AND localidad = 'Norte-Centro Histórico';
SELECT COUNT(*) AS eventos_campo_alegre_actualizados FROM eventos WHERE id_zona = 'ZD-01' AND UPPER(barrio) = 'CAMPO ALEGRE';