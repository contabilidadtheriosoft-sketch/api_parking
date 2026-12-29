WELCOME_EMAIL = '''
	<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Transitional//EN"
		  "http://www.w3.org/TR/xhtml1/DTD/xhtml1-transitional.dtd">
		<html xmlns="http://www.w3.org/1999/xhtml">
		<head>
		  <meta content="text/html; charset=utf-8" http-equiv="Content-Type" />
		  <meta content="width=device-width, initial-scale=1" name="viewport" />
		  <title>Bienvenido a [Nombre de tu Software]</title>

		  <!-- Google Fonts -->
		  <link href="https://fonts.googleapis.com/css?family=Nunito" rel="stylesheet" />

		  <style type="text/css">
		    img {
		      max-width: 600px;
		      outline: none;
		      text-decoration: none;
		      -ms-interpolation-mode: bicubic;
		    }
		    html,
		    body {
		      margin: 0;
		      padding: 0;
		      width: 100%;
		      height: 100%;
		      background: #ffffff;
		      color: #666666;
		      font-family: 'Nunito', Helvetica, Arial, sans-serif;
		      font-size: 16px;
		      -webkit-font-smoothing: antialiased;
		      -webkit-text-size-adjust: none;
		    }
		    a {
		      text-decoration: none;
		      color: #674299;
		      font-weight: 600;
		    }
		    a.button {
		      background-color: #674299;
		      border-radius: 4px;
		      color: #fff !important;
		      display: inline-block;
		      font-size: 18px;
		      font-weight: normal;
		      line-height: 50px;
		      text-align: center;
		      width: 320px;
		      -webkit-text-size-adjust: none;
		      margin: 20px auto;
		    }
		    table {
		      border-collapse: collapse !important;
		      margin: 0 auto;
		    }
		    .container {
		      width: 600px;
		      margin: 100px auto 50px auto;
		      background: #fff;
		      padding: 20px;
		      box-sizing: border-box;
		      border-radius: 8px;
		      box-shadow: 0 0 12px rgba(0, 0, 0, 0.05);
		    }
		    .headline {
		      font-size: 36px;
		      color: #444444;
		      margin-bottom: 20px;
		    }
		    .content {
		      color: #444444;
		      line-height: 1.5;
		      margin-bottom: 30px;
		    }
		    .footer {
		      font-size: 12px;
		      color: #999999;
		      text-align: center;
		      margin-top: 40px;
		    }
		    @media only screen and (max-width: 480px) {
		      .container {
		        width: 90% !important;
		        margin: 50px auto !important;
		      }
		      a.button {
		        width: 100% !important;
		        font-size: 16px !important;
		      }
		    }
		  </style>
		</head>

		<body>
		  <table role="presentation" class="container" cellpadding="0" cellspacing="0" width="600">
		    <tr>
		      <td align="center">
		        <!-- Logo -->
		        <img
		          src="https://proptech-kenya.firebaseapp.com/assets/images/logo.png"
		          alt="[Nombre de tu Software] Logo"
		          width="155"
		          height="155"
		          style="display: block; margin-bottom: 30px;"
		        />
		        <!-- Título -->
		        <h1 class="headline">¡Bienvenido a Evansoft!</h1>

		        <!-- Contenido principal -->
		        <p class="content">
		          Gracias por registrarte para una cuenta gratuita en <strong>Evansoft</strong>, el software administrativo
		          diseñado para simplificar la gestión de tu empresa. 
		        </p>
		        <p class="content">
		          Con nuestra plataforma, podrás manejar inventarios, facturación electrónica, nómina, clientes y más, todo desde un solo lugar.
		          ¡Optimiza tus procesos y gana tiempo para lo que realmente importa!
		        </p>

		        <p class="content">
		          Aquí están tus credenciales para comenzar:
		        </p>

		        <table role="presentation" cellpadding="5" cellspacing="0" width="100%" style="max-width: 400px; margin: 0 auto 30px auto; background: #f9f9f9; border-radius: 6px;">
		          <tr>
		            <td align="right" style="font-weight: 600; color: #444;">Nit:</td>
		            <td style="color: #444;">$(nit)</td>
		          </tr>
		          <tr>
		            <td align="right" style="font-weight: 600; color: #444;">Usuario:</td>
		            <td style="color: #444;">$(user_email)</td>
		          </tr>
		          <tr>
		            <td align="right" style="font-weight: 600; color: #444;">Contraseña:</td>
		            <td style="color: #444;">$(user_password)</td>
		          </tr>
		        </table>

		        <!-- Botón -->
		        <a href="$(url_login)" class="button" target="_blank" rel="noopener noreferrer">Inicia sesión y comienza a usarlo</a>

		        <p class="content" style="font-size: 14px; color: #666;">
		          Te recomendamos cambiar tu contraseña una vez inicies sesión por seguridad.
		        </p>

		        <!-- Pie de página -->
		        <p class="footer">
		          Si no solicitaste esta cuenta, por favor ignora este correo.<br />
		          &copy; 2025 Evansoft. Todos los derechos reservados.
		        </p>
		      </td>
		    </tr>
		  </table>
		</body>
		</html>

'''

LICENSE_EMAIL = '''
	<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Transitional//EN" "http://www.w3.org/TR/xhtml1/DTD/xhtml1-transitional.dtd">
	<html xmlns="http://www.w3.org/1999/xhtml">
	<head>
	  <meta content="text/html; charset=utf-8" http-equiv="Content-Type" />
	  <meta content="width=device-width, initial-scale=1" name="viewport" />
	  <title>Estado de tu licencia - Evansoft</title>

	  <!-- Google Fonts -->
	  <link href="https://fonts.googleapis.com/css?family=Nunito" rel="stylesheet" />

	  <style type="text/css">
	    img {
	      max-width: 600px;
	      outline: none;
	      text-decoration: none;
	      -ms-interpolation-mode: bicubic;
	    }
	    html, body {
	      margin: 0;
	      padding: 0;
	      width: 100%;
	      height: 100%;
	      background: #ffffff;
	      color: #666666;
	      font-family: 'Nunito', Helvetica, Arial, sans-serif;
	      font-size: 16px;
	      -webkit-font-smoothing: antialiased;
	      -webkit-text-size-adjust: none;
	    }
	    a {
	      text-decoration: none;
	      color: #674299;
	      font-weight: 600;
	    }
	    a.button {
	      background-color: #d9534f; /* rojo por alerta */
	      border-radius: 4px;
	      color: #fff !important;
	      display: inline-block;
	      font-size: 18px;
	      line-height: 50px;
	      text-align: center;
	      width: 320px;
	      margin: 20px auto;
	    }
	    table {
	      border-collapse: collapse !important;
	      margin: 0 auto;
	    }
	    .container {
	      width: 600px;
	      margin: 100px auto 50px auto;
	      background: #fff;
	      padding: 20px;
	      box-sizing: border-box;
	      border-radius: 8px;
	      box-shadow: 0 0 12px rgba(0, 0, 0, 0.05);
	    }
	    .headline {
	      font-size: 32px;
	      color: #444444;
	      margin-bottom: 20px;
	    }
	    .content {
	      color: #444444;
	      line-height: 1.5;
	      margin-bottom: 20px;
	    }
	    .alert {
	      padding: 15px;
	      border-radius: 6px;
	      margin-bottom: 25px;
	      font-weight: 600;
	    }
	    .expired {
	      background-color: #fdecea;
	      color: #d9534f;
	    }
	    .warning {
	      background-color: #fff4e5;
	      color: #f0ad4e;
	    }
	    .footer {
	      font-size: 12px;
	      color: #999999;
	      text-align: center;
	      margin-top: 40px;
	    }
	    @media only screen and (max-width: 480px) {
	      .container {
	        width: 90% !important;
	        margin: 50px auto !important;
	      }
	      a.button {
	        width: 100% !important;
	        font-size: 16px !important;
	      }
	    }
	  </style>
	</head>

	<body>
	  <table role="presentation" class="container" cellpadding="0" cellspacing="0" width="600">
	    <tr>
	      <td align="center">

	        <!-- Logo -->
	        <img
	          src="https://scontent-bog2-1.xx.fbcdn.net/v/t39.30808-6/380884694_122103927896046949_2812510430585222186_n.jpg?_nc_cat=100&ccb=1-7&_nc_sid=1d70fc&_nc_ohc=slHbvJYBokgQ7kNvwEMpAWQ&_nc_oc=Adqj8rVKADyNymsbJv4JzK0qJXMkJbJV4l9-zK0A5jQmdX3d3RgYoyqAulpNs540F-U&_nc_zt=23&_nc_ht=scontent-bog2-1.xx&_nc_gid=YyjkSZUgZedTEFGxJQx1XQ&_nc_ss=7b2a8&oh=00_Af2eA2bU9_VPaRQuRhC68BEvBotQ-5YKnlW-VISSmQnThg&oe=69EF85EB"
	          alt="Evansoft Logo"
	          width="120"
	          height="120"
	          style="display: block; margin-bottom: 25px;"
	        />

	        <!-- Título dinámico -->
	        <h1 class="headline">Estado de tu licencia</h1>

	        <!-- ALERTA DINÁMICA -->
	        <!-- type: expired | warning -->
	        <div class="alert $(type)">
	          $(message)
	        </div>

	        <!-- Contenido -->
	        <p class="content">
	          Tu acceso al sistema <strong>Evansoft</strong> depende del estado de tu licencia.
	          Para evitar interrupciones en tu operación (facturación, inventario, clientes, etc.),
	          es importante mantenerla activa.
	        </p>

	        <p class="content">
	          <strong>Datos de tu cuenta:</strong>
	        </p>

	        <a href="$(url_pago)" class="button" target="_blank">
	          Renovar licencia ahora
	        </a>

	        <p class="content" style="font-size: 14px; color: #666;">
	          Si ya realizaste el pago, puedes ignorar este mensaje.  
	          En caso contrario, te recomendamos renovarla lo antes posible para evitar bloqueos.
	        </p>

	        <p class="footer">
	          Evansoft - Sistema Administrativo<br/>
	          &copy; 2026 Todos los derechos reservados
	        </p>

	      </td>
	    </tr>
	  </table>
	</body>
</html>
'''



