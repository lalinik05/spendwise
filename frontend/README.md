# SpendWise Frontend

Welcome to the SpendWise frontend project! This project is built using Next.js and serves as the web interface for the SpendWise fintech ecosystem. Below you will find instructions on how to set up and run the project, as well as an overview of its structure and features.

## Project Structure

```
frontend/
├── app/                # Contains the main application pages
├── components/         # Reusable UI components
├── lib/                # Centralized API service
├── services/           # Authentication and other services
├── hooks/              # Custom React hooks
├── store/              # State management
├── types/              # TypeScript types and interfaces
├── styles/             # Global styles and Tailwind CSS configuration
├── public/             # Static assets
└── package.json        # Project metadata and dependencies
```

## Features

- **Responsive Design**: The application is designed to be mobile-friendly and responsive.
- **Dark/Light Mode**: Users can toggle between dark and light themes.
- **JWT Authentication**: Secure login and registration using JWT tokens.
- **Financial Analytics**: Visualize financial data with charts and insights.
- **Group Expense Management**: Manage group expenses and balances.
- **Reminders and Goals**: Set reminders for expenses and track savings goals.

## Getting Started

### Prerequisites

- Node.js (version 14 or higher)
- npm or yarn

### Installation

1. Clone the repository:

   ```
   git clone <repository-url>
   cd frontend
   ```

2. Install dependencies:

   ```
   npm install
   ```

   or

   ```
   yarn install
   ```

### Running the Development Server

To start the development server, run:

```
npm run dev
```

or

```
yarn dev
```

The application will be available at `http://localhost:3000`.

### Building for Production

To build the application for production, run:

```
npm run build
```

or

```
yarn build
```

Then, you can start the production server with:

```
npm start
```

or

```
yarn start
```

## API Integration

The frontend communicates with the existing Flask backend using Axios. Ensure that the backend is running and accessible at the specified API URL in your environment variables.

## Contributing

Contributions are welcome! Please feel free to submit a pull request or open an issue for any enhancements or bug fixes.

## License

This project is licensed under the MIT License. See the LICENSE file for more details.

---

Thank you for using SpendWise! We hope you enjoy managing your finances with our application.