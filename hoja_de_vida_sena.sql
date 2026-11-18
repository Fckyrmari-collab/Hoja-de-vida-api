-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Servidor: 127.0.0.1
-- Tiempo de generación: 18-11-2026 a las 04:09:56
-- Versión del servidor: 10.4.32-MariaDB
-- Versión de PHP: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Base de datos: `hoja_de_vida_sena`
--

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `aprendices`
--

CREATE TABLE `aprendices` (
  `id_aprendiz` int(11) NOT NULL,
  `foto` varchar(255) DEFAULT NULL,
  `nombre` varchar(150) NOT NULL,
  `edad` tinyint(3) UNSIGNED NOT NULL,
  `ciudad` varchar(100) NOT NULL,
  `correo` varchar(150) NOT NULL,
  `programa` varchar(150) NOT NULL,
  `ficha` int(11) NOT NULL,
  `jornada` enum('Mañana','Tarde','Noche','Mixta') NOT NULL DEFAULT 'Mañana',
  `fecha_registro` timestamp NOT NULL DEFAULT current_timestamp(),
  `id_usuario` int(11) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

--
-- Volcado de datos para la tabla `aprendices`
--

INSERT INTO `aprendices` (`id_aprendiz`, `foto`, `nombre`, `edad`, `ciudad`, `correo`, `programa`, `ficha`, `jornada`, `fecha_registro`, `id_usuario`) VALUES
(1, NULL, 'Juan Pérez', 22, 'Bogotá', 'juan.perez@sena.edu.co', 'ADSO', 2758934, 'Mañana', '2026-11-18 01:50:20', 1),
(12, NULL, 'Diego Gómez', 21, 'Bogotá', 'dlop.gomez@sena.edu.co', 'Análisis y Desarrollo de Software', 2857412, 'Mañana', '2026-11-18 02:34:50', 5),
(13, NULL, 'Diego Gómez', 21, 'Bogotá', 'diego.nuevo@sena.edu.co', 'Análisis y Desarrollo de Software', 2857412, 'Mañana', '2026-11-18 02:45:01', 6);

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `cursos`
--

CREATE TABLE `cursos` (
  `id_curso` int(11) NOT NULL,
  `id_academico` int(11) NOT NULL,
  `nombre_curso` varchar(150) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

--
-- Volcado de datos para la tabla `cursos`
--

INSERT INTO `cursos` (`id_curso`, `id_academico`, `nombre_curso`) VALUES
(1, 1, 'React'),
(2, 1, 'Bases de Datos MySQL');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `experiencias`
--

CREATE TABLE `experiencias` (
  `id_experiencia` int(11) NOT NULL,
  `id_aprendiz` int(11) NOT NULL,
  `empresa` varchar(150) NOT NULL,
  `cargo` varchar(150) NOT NULL,
  `tiempo` varchar(50) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

--
-- Volcado de datos para la tabla `experiencias`
--

INSERT INTO `experiencias` (`id_experiencia`, `id_aprendiz`, `empresa`, `cargo`, `tiempo`) VALUES
(1, 1, 'Tech Solutions', 'Desarrollador Frontend', '1 año');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `funciones`
--

CREATE TABLE `funciones` (
  `id_funcion` int(11) NOT NULL,
  `id_experiencia` int(11) NOT NULL,
  `nombre_funcion` varchar(150) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

--
-- Volcado de datos para la tabla `funciones`
--

INSERT INTO `funciones` (`id_funcion`, `id_experiencia`, `nombre_funcion`) VALUES
(1, 1, 'Desarrollo de páginas web'),
(2, 1, 'Mantenimiento de aplicaciones');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `habilidades`
--

CREATE TABLE `habilidades` (
  `id_habilidad` int(11) NOT NULL,
  `id_experiencia` int(11) NOT NULL,
  `nombre_habilidad` varchar(100) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

--
-- Volcado de datos para la tabla `habilidades`
--

INSERT INTO `habilidades` (`id_habilidad`, `id_experiencia`, `nombre_habilidad`) VALUES
(1, 1, 'React'),
(2, 1, 'JavaScript');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `informacion_academica`
--

CREATE TABLE `informacion_academica` (
  `id_academico` int(11) NOT NULL,
  `id_aprendiz` int(11) NOT NULL,
  `nivel` varchar(100) NOT NULL,
  `titulo` varchar(150) NOT NULL,
  `institucion` varchar(150) NOT NULL,
  `graduacion` varchar(10) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

--
-- Volcado de datos para la tabla `informacion_academica`
--

INSERT INTO `informacion_academica` (`id_academico`, `id_aprendiz`, `nivel`, `titulo`, `institucion`, `graduacion`) VALUES
(1, 1, 'Tecnólogo', 'Analista y Desarrollador de Software', 'SENA', '2026');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `usuarios`
--

CREATE TABLE `usuarios` (
  `id_usuario` int(11) NOT NULL,
  `nombre_usuario` varchar(50) NOT NULL,
  `correo` varchar(150) NOT NULL,
  `password` varchar(255) NOT NULL,
  `rol` enum('Administrador','Reclutador','Aprendiz') NOT NULL DEFAULT 'Aprendiz',
  `estado` enum('Activo','Inactivo') NOT NULL DEFAULT 'Activo',
  `fecha_nacimiento` date NOT NULL,
  `fecha_creacion` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

--
-- Volcado de datos para la tabla `usuarios`
--

INSERT INTO `usuarios` (`id_usuario`, `nombre_usuario`, `correo`, `password`, `rol`, `estado`, `fecha_nacimiento`, `fecha_creacion`) VALUES
(1, 'juanperez', 'juan.perez@sena.edu.co', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', 'Aprendiz', 'Activo', '2004-03-15', '2026-11-18 01:50:20'),
(2, 'admin', 'admin@sena.edu.co', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', 'Administrador', 'Activo', '1990-01-01', '2026-11-18 01:50:20'),
(3, 'carlos_gomez', 'carlos.gomez@sena.edu.co', 'scrypt:32768:8:1$ra3GFWfPJDKTkFwN$fec2dde452fe737fa6baa0828f511fa759504fdae69371adbcb1e6ea3dc0a57fc3efb22b0fd911b84cee614a1d1181cbccd2bacaa3113aa1b149e330d83ef172', 'Aprendiz', 'Activo', '2005-04-12', '2026-11-18 02:24:20'),
(4, 'Diana', 'mayo.gomez@sena.edu.co', 'scrypt:32768:8:1$XIDSNi29OemvTRsL$52b3dcf059fce04944aaf72888b1885db3581847df1e4484999720c619903d878e4de0642c6f7beac102fe50625ad3ac099a264d39ccb2d9558488fb1df5b436', 'Reclutador', 'Activo', '2005-04-19', '2026-11-18 02:24:51'),
(5, 'Diego', 'dlop.gomez@sena.edu.co', 'scrypt:32768:8:1$JLOTUsEn8B2HBsfj$48a79b5b08c9f5dbd0fac95c77838b1d168bc6a83050ae5e7126d8d78d8ba6d6a316e0a61601cf4beb649cf343e16cbe03a3a1df0234afd867221ce480807db0', 'Aprendiz', 'Activo', '2005-04-24', '2026-11-18 02:25:18'),
(6, 'diego_nuevo', 'diego.nuevo@sena.edu.co', 'scrypt:32768:8:1$9h2Wb52FFnU3Lnxt$4eb566f11202cfbf30229d774cc3835aeba7e01787f632d66dc6be3aa870440b6ec3e4c3e29e5d38c79e7b243df2bb6ce8b05839400f7a09b41d63bd9939be50', 'Aprendiz', 'Activo', '2005-04-24', '2026-11-18 02:40:33'),
(7, 'reclutador_admin', 'reclutador@sena.edu.co', 'scrypt:32768:8:1$4pfKEPLUWBurMkov$b84afd6f4d7c0663d51434cadb12f4f9e8ec9ca4911b782affdea061c1732c7eca4fb97aecb747c01035a2a4879a82f56d636195ea5ede204e4743474b976b87', 'Reclutador', 'Activo', '1995-05-10', '2026-11-18 02:59:16');

--
-- Índices para tablas volcadas
--

--
-- Indices de la tabla `aprendices`
--
ALTER TABLE `aprendices`
  ADD PRIMARY KEY (`id_aprendiz`),
  ADD UNIQUE KEY `uq_correo` (`correo`),
  ADD UNIQUE KEY `id_usuario` (`id_usuario`);

--
-- Indices de la tabla `cursos`
--
ALTER TABLE `cursos`
  ADD PRIMARY KEY (`id_curso`),
  ADD KEY `fk_curso_academico` (`id_academico`);

--
-- Indices de la tabla `experiencias`
--
ALTER TABLE `experiencias`
  ADD PRIMARY KEY (`id_experiencia`),
  ADD KEY `fk_experiencia_aprendiz` (`id_aprendiz`);

--
-- Indices de la tabla `funciones`
--
ALTER TABLE `funciones`
  ADD PRIMARY KEY (`id_funcion`),
  ADD KEY `fk_funcion_experiencia` (`id_experiencia`);

--
-- Indices de la tabla `habilidades`
--
ALTER TABLE `habilidades`
  ADD PRIMARY KEY (`id_habilidad`),
  ADD KEY `fk_habilidad_experiencia` (`id_experiencia`);

--
-- Indices de la tabla `informacion_academica`
--
ALTER TABLE `informacion_academica`
  ADD PRIMARY KEY (`id_academico`),
  ADD UNIQUE KEY `uq_academico_aprendiz` (`id_aprendiz`);

--
-- Indices de la tabla `usuarios`
--
ALTER TABLE `usuarios`
  ADD PRIMARY KEY (`id_usuario`),
  ADD UNIQUE KEY `uq_usuario_nombre` (`nombre_usuario`),
  ADD UNIQUE KEY `uq_usuario_correo` (`correo`);

--
-- AUTO_INCREMENT de las tablas volcadas
--

--
-- AUTO_INCREMENT de la tabla `aprendices`
--
ALTER TABLE `aprendices`
  MODIFY `id_aprendiz` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=14;

--
-- AUTO_INCREMENT de la tabla `cursos`
--
ALTER TABLE `cursos`
  MODIFY `id_curso` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT de la tabla `experiencias`
--
ALTER TABLE `experiencias`
  MODIFY `id_experiencia` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT de la tabla `funciones`
--
ALTER TABLE `funciones`
  MODIFY `id_funcion` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT de la tabla `habilidades`
--
ALTER TABLE `habilidades`
  MODIFY `id_habilidad` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT de la tabla `informacion_academica`
--
ALTER TABLE `informacion_academica`
  MODIFY `id_academico` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT de la tabla `usuarios`
--
ALTER TABLE `usuarios`
  MODIFY `id_usuario` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=8;

--
-- Restricciones para tablas volcadas
--

--
-- Filtros para la tabla `aprendices`
--
ALTER TABLE `aprendices`
  ADD CONSTRAINT `fk_aprendiz_usuario` FOREIGN KEY (`id_usuario`) REFERENCES `usuarios` (`id_usuario`);

--
-- Filtros para la tabla `cursos`
--
ALTER TABLE `cursos`
  ADD CONSTRAINT `fk_curso_academico` FOREIGN KEY (`id_academico`) REFERENCES `informacion_academica` (`id_academico`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Filtros para la tabla `experiencias`
--
ALTER TABLE `experiencias`
  ADD CONSTRAINT `fk_experiencia_aprendiz` FOREIGN KEY (`id_aprendiz`) REFERENCES `aprendices` (`id_aprendiz`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Filtros para la tabla `funciones`
--
ALTER TABLE `funciones`
  ADD CONSTRAINT `fk_funcion_experiencia` FOREIGN KEY (`id_experiencia`) REFERENCES `experiencias` (`id_experiencia`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Filtros para la tabla `habilidades`
--
ALTER TABLE `habilidades`
  ADD CONSTRAINT `fk_habilidad_experiencia` FOREIGN KEY (`id_experiencia`) REFERENCES `experiencias` (`id_experiencia`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Filtros para la tabla `informacion_academica`
--
ALTER TABLE `informacion_academica`
  ADD CONSTRAINT `fk_academico_aprendiz` FOREIGN KEY (`id_aprendiz`) REFERENCES `aprendices` (`id_aprendiz`) ON DELETE CASCADE ON UPDATE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
